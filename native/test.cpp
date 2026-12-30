#include "imgsqueezifier.hpp"
#include <opencv2/imgcodecs.hpp>
#include <iostream>
#include <random>

int main()
{
    namespace fs = std::filesystem;
    const auto root = fs::temp_directory_path() / ("imgsqueeze-test-" + std::to_string(std::random_device{}()));
    fs::create_directory(root);
    int status = 0;
    try
    {
        cv::Mat pixels(300, 512, CV_8UC3);
        cv::randu(pixels, 0, 256);
        const auto source = root / "input.png", destination = root / "output.jpg";
        if (!cv::imwrite(source.string(), pixels))
            throw std::runtime_error("Could not create test image");
        imgsqueezifier::Options options;
        options.weight = 10000;
        const auto result = imgsqueezifier::resize_image(source, destination, options);
        if (result.output_bytes > 10000 || result.output_bytes != fs::file_size(destination) ||
            cv::imread(destination.string()).size() != result.size)
            throw std::runtime_error("Invalid measured output");
        options.weight = 1;
        options.remove_original = true;
        const auto impossible = root / "impossible.png";
        bool rejected = false;
        try { imgsqueezifier::resize_image(source, impossible, options); }
        catch (const std::exception&) { rejected = true; }
        if (!rejected || !fs::exists(source) || fs::exists(impossible))
            throw std::runtime_error("Failed encoding did not preserve the source");
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << '\n';
        status = 1;
    }
    fs::remove_all(root);
    return status;
}
