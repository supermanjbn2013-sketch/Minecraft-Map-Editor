"""Deterministic geometry checks for cross-world terrain placement.

These tests validate the coordinate and blend-weight invariants used by the
native operator. The CI source audit separately checks that the C++ path uses
the same operations; these are not a substitute for an in-game placement test.
"""
import math
import unittest


def chunk_and_local(block_coordinate: int) -> tuple[int, int]:
    chunk = block_coordinate // 16
    return chunk, block_coordinate - chunk * 16


def smooth_blend_weight(distance: int, width: int) -> float:
    if width <= 0 or distance <= 0 or distance > width:
        return 0.0
    t = distance / (width + 1)
    smooth = t * t * (3.0 - 2.0 * t)
    return 1.0 - smooth


def blended_height(destination_y: int, source_y: int, distance: int,
                   width: int, min_y: int, max_y: int) -> int:
    weight = smooth_blend_weight(distance, width)
    raw = destination_y + (source_y - destination_y) * weight
    desired = math.floor(raw + 0.5) if raw >= 0 else math.ceil(raw - 0.5)
    desired = max(destination_y - width * 2,
                  min(destination_y + width * 2, desired))
    return max(min_y, min(max_y, desired))


class PlacementGeometryTests(unittest.TestCase):
    def test_negative_coordinates_use_floor_chunk_mapping(self):
        expected = {
            -33: (-3, 15),
            -32: (-2, 0),
            -17: (-2, 15),
            -16: (-1, 0),
            -1: (-1, 15),
            0: (0, 0),
            15: (0, 15),
            16: (1, 0),
            17: (1, 1),
        }
        for coordinate, pair in expected.items():
            with self.subTest(coordinate=coordinate):
                self.assertEqual(chunk_and_local(coordinate), pair)

    def test_chunk_edges_keep_local_coordinates_in_range(self):
        for coordinate in range(-1025, 1026):
            chunk, local = chunk_and_local(coordinate)
            self.assertEqual(chunk * 16 + local, coordinate)
            self.assertGreaterEqual(local, 0)
            self.assertLess(local, 16)

    def test_blend_weight_falls_toward_outer_edge(self):
        for width in range(1, 17):
            weights = [smooth_blend_weight(d, width)
                       for d in range(1, width + 1)]
            self.assertTrue(all(a > b for a, b in zip(weights, weights[1:])))
            self.assertGreater(weights[0], 0.0)
            if width > 1:
                self.assertLess(weights[-1], weights[0])
            else:
                self.assertEqual(weights[-1], weights[0])

    def test_zero_width_disables_blending(self):
        self.assertEqual(smooth_blend_weight(1, 0), 0.0)
        self.assertEqual(smooth_blend_weight(1, -1), 0.0)

    def test_vertical_shift_is_bounded_and_respects_world_height(self):
        for width in range(1, 17):
            for destination in (-60, 0, 120, 300):
                for source in (-100, 400):
                    result = blended_height(destination, source, 1, width, -64, 319)
                    self.assertGreaterEqual(result, -64)
                    self.assertLessEqual(result, 319)
                    self.assertLessEqual(abs(result - destination), width * 2)

    def test_edge_distance_outside_footprint(self):
        # The first column outside the footprint is distance one; the
        # footprint itself is distance zero and must not be blended.
        self.assertEqual(smooth_blend_weight(0, 6), 0.0)
        self.assertGreater(smooth_blend_weight(1, 6), 0.0)
        self.assertEqual(smooth_blend_weight(7, 6), 0.0)


if __name__ == "__main__":
    unittest.main()
