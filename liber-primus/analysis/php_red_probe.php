<?php
// What reduction does THIS php use for mt_rand(0,28)?  Compare against the three model
// reductions on the same 31-bit draws, so the label on each swept cell can be checked.
$seeds = [12345, 1399000000];
$out = [];
foreach ($seeds as $s) {
  @mt_srand($s, MT_RAND_MT19937);
  $r31 = []; $rng = [];
  for ($i = 0; $i < 2000; $i++) { $r31[] = mt_rand(); }
  @mt_srand($s, MT_RAND_MT19937);
  for ($i = 0; $i < 2000; $i++) { $rng[] = mt_rand(0, 28); }
  $out[] = ["seed"=>$s, "r31"=>$r31, "rng"=>$rng];
}
echo json_encode($out);
