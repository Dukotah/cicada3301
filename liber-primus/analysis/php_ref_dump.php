<?php
// Dump raw 31-bit mt_rand() draws for both seeding modes, for the python gate.
$seeds = [1, 12345, 1399000000, 2147483647, 4294967295];
$out = [];
foreach ($seeds as $s) {
  foreach (["MT_RAND_PHP","MT_RAND_MT19937"] as $m) {
    @mt_srand($s, constant($m));
    $d = [];
    for ($i = 0; $i < 2000; $i++) $d[] = mt_rand();
    $out[] = ["seed"=>$s, "mode"=>$m, "draws"=>$d];
  }
}
echo json_encode($out);
