#include "imgsqueezifier.hpp"
#include <algorithm>
#include <cctype>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace fs = std::filesystem;

int main(int argc, char** argv)
{
    try
    {
        imgsqueezifier::Options options;
        fs::path directory, output;
        bool recursive = false;
        auto value = [&](int& i) -> std::string {
            if (++i >= argc)
                throw std::invalid_argument("Missing value for " + std::string(argv[i - 1]));
            return argv[i];
        };
        auto integer = [&](int& i) {
            const auto text = value(i);
            std::size_t end = 0;
            const auto parsed = std::stoll(text, &end);
            if (end != text.size() || parsed <= 0 || parsed > std::numeric_limits<int>::max())
                throw std::invalid_argument("Expected a positive integer: " + text);
            return static_cast<int>(parsed);
        };
        for (int i = 1; i < argc; ++i)
        {
            const std::string argument = argv[i];
            if (argument == "--help")
            {
                std::cout << "Usage: imgsqueezifier-cpp --dir PATH [--size W H] [--weight BYTES]\n"
                          << "  [--recursive] [--fit] [--quality N] [--min-quality N]\n"
                          << "  [--output-dir PATH] [--overwrite] [--remove]\n";
                return 0;
            }
            if (argument == "--dir") directory = value(i);
            else if (argument == "--output-dir") output = value(i);
            else if (argument == "--size")
            {
                const int width = integer(i), height = integer(i);
                options.size = cv::Size(width, height);
            }
            else if (argument == "--weight") options.weight = integer(i);
            else if (argument == "--quality") options.quality = integer(i);
            else if (argument == "--min-quality") options.min_quality = integer(i);
            else if (argument == "--fit") options.keep_aspect = true;
            else if (argument == "--recursive") recursive = true;
            else if (argument == "--overwrite") options.overwrite = true;
            else if (argument == "--remove") options.remove_original = true;
            else throw std::invalid_argument("Unknown argument: " + argument);
        }
        if (directory.empty() || !fs::is_directory(directory) || (!options.size && !options.weight))
            throw std::invalid_argument("Specify a valid --dir and --size or --weight");
        directory = fs::canonical(directory);
        if (!output.empty())
        {
            output = fs::weakly_canonical(output);
            if (output == directory)
                throw std::invalid_argument("Output directory must differ from input");
        }
        std::vector<fs::path> files;
        auto collect = [&](const fs::directory_entry& entry) {
            if (!entry.is_regular_file() || entry.is_symlink())
                return;
            const auto path = entry.path();
            if (path.filename().string().rfind("resized_", 0) == 0)
                return;
            if (!output.empty())
            {
                const auto relative = path.lexically_relative(output);
                const auto output_relative = output.lexically_relative(directory);
                if (!output_relative.empty() && *output_relative.begin() != ".." &&
                    !relative.empty() && *relative.begin() != "..")
                    return;
            }
            auto extension = path.extension().string();
            std::transform(extension.begin(), extension.end(), extension.begin(),
                           [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
            if (extension == ".png" || extension == ".jpg" || extension == ".jpeg" || extension == ".webp")
                files.push_back(path);
        };
        if (recursive)
            for (const auto& entry : fs::recursive_directory_iterator(directory)) collect(entry);
        else
            for (const auto& entry : fs::directory_iterator(directory)) collect(entry);
        std::sort(files.begin(), files.end());
        for (const auto& source : files)
        {
            const auto destination = output.empty()
                ? source.parent_path() / ("resized_" + source.filename().string())
                : output / source.lexically_relative(directory);
            const auto result = imgsqueezifier::resize_image(source, destination, options);
            std::cout << destination << ": " << result.size.width << 'x' << result.size.height
                      << ", " << result.output_bytes << " bytes\n";
        }
        std::cout << "Processed " << files.size() << " image(s)\n";
        return 0;
    }
    catch (const std::exception& error)
    {
        std::cerr << "imgsqueezifier: " << error.what() << '\n';
        return 1;
    }
}
