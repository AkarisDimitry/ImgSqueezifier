#include "imgsqueezifier.hpp"
#include <opencv2/imgcodecs.hpp>
#include <opencv2/imgproc.hpp>
#include <algorithm>
#include <cctype>
#include <cmath>
#include <fstream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

namespace imgsqueezifier
{
namespace
{
using Bytes = std::vector<unsigned char>;

std::string extension(const fs::path& path)
{
    auto result = path.extension().string();
    std::transform(result.begin(), result.end(), result.begin(),
                   [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
    return result;
}

Bytes encode(const cv::Mat& image, const std::string& format, int quality)
{
    std::vector<int> parameters;
    if (format == ".png")
        parameters = {cv::IMWRITE_PNG_COMPRESSION, 9};
    else if (format == ".webp")
        parameters = {cv::IMWRITE_WEBP_QUALITY, quality};
    else
        parameters = {cv::IMWRITE_JPEG_QUALITY, quality, cv::IMWRITE_JPEG_OPTIMIZE, 1};
    Bytes result;
    if (!cv::imencode(format, image, result, parameters))
        throw std::runtime_error("Could not encode image");
    return result;
}

void publish(const fs::path& destination, const Bytes& data, bool overwrite)
{
    const auto parent = destination.has_parent_path() ? destination.parent_path() : fs::path(".");
    fs::create_directories(parent);
    const auto temporary_directory = parent / (".squeeze-" + std::to_string(std::random_device{}()));
    if (!fs::create_directory(temporary_directory))
        throw std::runtime_error("Could not reserve a temporary output directory");
    const auto temporary = temporary_directory / "output";
    try
    {
        std::ofstream output(temporary, std::ios::binary);
        output.write(reinterpret_cast<const char*>(data.data()), static_cast<std::streamsize>(data.size()));
        output.close();
        if (!output)
            throw std::runtime_error("Could not write image");
        if (overwrite)
            fs::rename(temporary, destination);
        else
            fs::create_hard_link(temporary, destination);
        fs::remove_all(temporary_directory);
    }
    catch (...)
    {
        std::error_code error;
        fs::remove_all(temporary_directory, error);
        throw;
    }
}
}

Result resize_image(const fs::path& source, const fs::path& destination, const Options& options)
{
    if (fs::weakly_canonical(source) == fs::weakly_canonical(destination))
        throw std::invalid_argument("Source and output must differ");
    if (!options.overwrite && fs::exists(destination))
        throw std::runtime_error("Output already exists: " + destination.string());
    if ((options.size && (options.size->width <= 0 || options.size->height <= 0)) ||
        (options.weight && *options.weight == 0) || options.min_quality < 1 ||
        options.quality > 100 || options.min_quality > options.quality)
        throw std::invalid_argument("Invalid image constraints");
    const auto format = extension(destination);
    if (format != ".png" && format != ".jpg" && format != ".jpeg" && format != ".webp")
        throw std::invalid_argument("Unsupported output extension");
    const auto original_bytes = fs::file_size(source);
    cv::Mat original = cv::imread(source.string(), cv::IMREAD_UNCHANGED);
    if (original.empty())
        throw std::runtime_error("Could not read image: " + source.string());
    if ((format == ".jpg" || format == ".jpeg") && original.channels() == 4)
        cv::cvtColor(original, original, cv::COLOR_BGRA2BGR);
    auto size = options.size.value_or(original.size());
    if (options.size && options.keep_aspect)
    {
        const double scale = std::min(double(size.width) / original.cols,
                                      double(size.height) / original.rows);
        size = {std::max(1, int(std::round(scale * original.cols))),
                std::max(1, int(std::round(scale * original.rows)))};
    }

    Bytes best;
    int selected_quality = options.quality;
    while (true)
    {
        cv::Mat current;
        if (size == original.size())
            current = original;
        else
            cv::resize(original, current, size, 0, 0,
                       size.area() < original.size().area() ? cv::INTER_AREA : cv::INTER_CUBIC);
        selected_quality = options.quality;
        best = encode(current, format, selected_quality);
        if (!options.weight || best.size() <= *options.weight)
            break;
        if (format != ".png" && options.min_quality < options.quality)
        {
            best = encode(current, format, options.min_quality);
            if (best.size() <= *options.weight)
            {
                selected_quality = options.min_quality;
                int low = options.min_quality + 1, high = options.quality - 1;
                while (low <= high)
                {
                    const int middle = (low + high) / 2;
                    auto candidate = encode(current, format, middle);
                    if (candidate.size() <= *options.weight)
                    {
                        best = std::move(candidate);
                        selected_quality = middle;
                        low = middle + 1;
                    }
                    else
                        high = middle - 1;
                }
                break;
            }
        }
        if (size == cv::Size(1, 1))
            throw std::runtime_error("Cannot satisfy encoded byte limit");
        const double scale = std::clamp(0.93 * std::sqrt(double(*options.weight) / best.size()), 0.25, 0.85);
        size = {std::max(1, int(size.width * scale)), std::max(1, int(size.height * scale))};
    }
    publish(destination, best, options.overwrite);
    if (options.remove_original)
        fs::remove(source);
    return {size, original_bytes, best.size(), format == ".png" ? -1 : selected_quality};
}
}
