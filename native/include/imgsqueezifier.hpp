#pragma once

#include <cstdint>
#include <filesystem>
#include <optional>
#include <opencv2/core.hpp>

namespace imgsqueezifier
{
struct Options
{
    std::optional<cv::Size> size;
    std::optional<std::uintmax_t> weight;
    int quality = 92;
    int min_quality = 35;
    bool keep_aspect = false;
    bool overwrite = false;
    bool remove_original = false;
};

struct Result
{
    cv::Size size;
    std::uintmax_t original_bytes;
    std::uintmax_t output_bytes;
    int quality;
};

Result resize_image(const std::filesystem::path& source,
                    const std::filesystem::path& destination,
                    const Options& options = {});
}
