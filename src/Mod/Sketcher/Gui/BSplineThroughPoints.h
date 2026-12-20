// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once

#include <algorithm>
#include <array>
#include <optional>
#include <vector>

#include <Base/Tools2D.h>

namespace SketcherGui::BSplineThroughPoints
{
using Point = Base::Vector2d;
enum class PointType { Smooth, Straight, Corner };

struct Handles
{
    PointType type = PointType::Smooth;
    Point incoming;
    Point outgoing;
};

using HandleList = std::vector<std::optional<Handles>>;
using StraightSpans = std::vector<bool>;

inline bool isStraight(const StraightSpans& spans, size_t index)
{
    return index < spans.size() && spans[index];
}

inline Handles defaultHandles(const std::vector<Point>& points, size_t index)
{
    const auto last = points.size() - 1;
    const Point tangent = (points[std::min(last, index + 1)]
                           - points[index == 0 ? 0 : index - 1]) / 6.0;
    return {PointType::Smooth, -1.0 * tangent, tangent};
}

inline Handles handlesAt(const std::vector<Point>& points, const HandleList& handles, size_t index)
{
    if (index < handles.size() && handles[index]) {
        return *handles[index];
    }
    return defaultHandles(points, index);
}

inline Point withLength(Point direction, double length)
{
    const auto magnitude = direction.Length();
    return magnitude > 0.0 ? (length / magnitude) * direction : Point {};
}

inline Handles effectiveHandles(const std::vector<Point>& points, const HandleList& handles,
                                 const StraightSpans& spans, size_t index)
{
    auto result = handlesAt(points, handles, index);
    const bool before = index > 0 && isStraight(spans, index - 1);
    const bool after = isStraight(spans, index);
    if (before && after) {
        result.type = PointType::Corner;
    }
    else if (index > 0 && index + 1 < points.size() && before != after
             && result.type != PointType::Corner) {
        result.type = PointType::Straight;
        auto& curvedHandle = before ? result.outgoing : result.incoming;
        const auto neighbor = before ? index - 1 : index + 1;
        curvedHandle = withLength(points[index] - points[neighbor], curvedHandle.Length());
    }
    return result;
}

inline Handles dragHandle(Handles initial, bool outgoing, Point offset, bool lineJoin)
{
    auto& active = outgoing ? initial.outgoing : initial.incoming;
    auto& other = outgoing ? initial.incoming : initial.outgoing;
    if (lineJoin && initial.type != PointType::Corner) {
        const auto direction = withLength(active, 1.0);
        active = std::max(active.Length() * 0.01, offset * direction) * direction;
        return initial;
    }
    active = offset;
    if (initial.type == PointType::Smooth) {
        other = -1.0 * offset;
    }
    else if (initial.type == PointType::Straight && offset.Length() > 0.0) {
        other = withLength(offset, -other.Length());
    }
    return initial;
}

inline std::array<Point, 4> controls(const std::vector<Point>& points, const HandleList& handles,
                                     const StraightSpans& spans, size_t index)
{
    const auto a = points[index];
    const auto b = points[index + 1];
    if (isStraight(spans, index)) {
        const auto third = (b - a) / 3.0;
        return {a, a + third, b - third, b};
    }
    return {a, a + effectiveHandles(points, handles, spans, index).outgoing,
            b + effectiveHandles(points, handles, spans, index + 1).incoming, b};
}
}
