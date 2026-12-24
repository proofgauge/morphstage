# Cloth contact broad-phase optimization

The outer/inner contact query originally scanned all input sample points for each outer triangle's axis-aligned reach box. The revised helper sorts the widest sample axis once, queries an inclusive interval, then applies exactly the same three-axis comparison and restores the original ascending sample-index order. Small input arrays, non-finite inputs or near-full candidate ranges use the former full scan. The triangle ordering, narrow phase, distances, threshold and tie decisions are unchanged.

The tests compare the new box results against the previous full scan and compare complete contact-query output arrays with the old broad phase under seeded numeric fixtures. They are not a replacement for authentic GNM clothes tests. A synthetic timing diagnostic reports the isolated query stage, not full production speed or garment quality. Real GNM collision tests and actual visual inspection are still required.
