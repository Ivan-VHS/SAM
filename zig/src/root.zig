const std = @import("std");

export fn ivhs_sam_zig_abi_version() callconv(.c) u32 {
    return 1;
}

/// Checks a bounded queue reservation and returns remaining capacity.
/// Status: 0 success, 1 null output, 2 corrupt current state, 3 capacity exceeded.
export fn ivhs_sam_validate_queue_reservation(
    capacity: u32,
    used: u32,
    requested: u32,
    out_remaining: ?*u32,
) callconv(.c) u8 {
    const destination = out_remaining orelse return 1;
    if (used > capacity) return 2;
    const available = capacity - used;
    if (requested > available) return 3;
    destination.* = available - requested;
    return 0;
}

test "queue reservation returns exact remaining capacity" {
    var remaining: u32 = 0;
    try std.testing.expectEqual(@as(u8, 0), ivhs_sam_validate_queue_reservation(128, 32, 16, &remaining));
    try std.testing.expectEqual(@as(u32, 80), remaining);
}

test "queue reservation distinguishes corrupt state from overload" {
    var remaining: u32 = 0;
    try std.testing.expectEqual(@as(u8, 2), ivhs_sam_validate_queue_reservation(8, 9, 0, &remaining));
    try std.testing.expectEqual(@as(u8, 3), ivhs_sam_validate_queue_reservation(8, 7, 2, &remaining));
    try std.testing.expectEqual(@as(u8, 1), ivhs_sam_validate_queue_reservation(8, 0, 0, null));
}
