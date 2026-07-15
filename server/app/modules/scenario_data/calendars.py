from .models import ResourceCapacityInterval, validate_complete_calendar


def compile_capacity_calendar(
    base: tuple[ResourceCapacityInterval, ...],
    *,
    horizon: int,
    closure_minutes: int,
    capacity_ceiling: int | None = None,
    forced_closed: bool = False,
) -> tuple[ResourceCapacityInterval, ...]:
    boundaries = {0, horizon, closure_minutes}
    for interval in base:
        boundaries.add(interval.start_minute)
        boundaries.add(interval.end_minute)
    ordered = sorted(boundaries)

    compiled: list[ResourceCapacityInterval] = []
    for start, end in zip(ordered, ordered[1:], strict=False):
        if start >= base[-1].end_minute:
            base_capacity = base[-1].capacity
        else:
            base_capacity = next(
                interval.capacity
                for interval in base
                if interval.start_minute <= start < interval.end_minute
            )
        if forced_closed or start < closure_minutes:
            capacity = 0
        elif capacity_ceiling is None:
            capacity = base_capacity
        else:
            capacity = min(base_capacity, capacity_ceiling)

        if compiled and compiled[-1].capacity == capacity:
            previous = compiled.pop()
            compiled.append(
                ResourceCapacityInterval(
                    start_minute=previous.start_minute,
                    end_minute=end,
                    capacity=capacity,
                )
            )
        else:
            compiled.append(
                ResourceCapacityInterval(
                    start_minute=start,
                    end_minute=end,
                    capacity=capacity,
                )
            )

    result = tuple(compiled)
    validate_complete_calendar(result, horizon, "compiled calendar")
    return result
