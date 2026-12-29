<?php
/**
 * T1: Pointseries_model::has_hint_flag の判定表（ressys-u23-filter-2026-12）
 * 使い方: docker exec -i <ressysコンテナ> php -- <Pointseries_model.php のパス> < test_has_hint_flag.php
 * CodeIgniter を起動せずに検査するため CI_Model をスタブする。
 */
if (!class_exists('CI_Model')) {
	class CI_Model {}
}
// モデルが APPPATH 基準で require_once する（main の point-series-tab-order 以降）ため、モデルの位置から定める
if (!defined('APPPATH')) define('APPPATH', dirname(dirname(realpath($argv[1]))) . '/');
if (!defined('BASEPATH')) define('BASEPATH', APPPATH);
require $argv[1];

$cases = array(
	// [hint, flag, 期待値, 説明]
	array(NULL, 'u23_filter', FALSE, 'hint が NULL'),
	array('', 'u23_filter', FALSE, 'hint が空'),
	array('u23_filter', 'u23_filter', TRUE, 'フラグのみ'),
	array(' u23_filter ', 'u23_filter', TRUE, '前後に空白'),
	array('race_count:6,u23_filter', 'u23_filter', TRUE, '他キーの後ろ'),
	array('u23_filter,race_count:6,only_jcfer', 'u23_filter', TRUE, '先頭'),
	array('race_count:6, u23_filter ,cat_limit:C1', 'u23_filter', TRUE, '中間・空白あり'),
	array('race_count:6,only_jcfer', 'u23_filter', FALSE, 'フラグなし'),
	array('u23_filter:1', 'u23_filter', FALSE, 'key:value 形式は一致しない'),
	array('xu23_filter', 'u23_filter', FALSE, '前方に余分な文字'),
	array('u23_filters', 'u23_filter', FALSE, '後方に余分な文字'),
	array('U23_FILTER', 'u23_filter', FALSE, '大文字は一致しない'),
	array('u23_filter', '', FALSE, 'flag が空'),
);

$fail = 0;
foreach ($cases as $c) {
	$series = ($c[0] === NULL) ? array('hint' => NULL) : array('hint' => $c[0]);
	$got = Pointseries_model::has_hint_flag($series, $c[1]);
	$ok = ($got === $c[2]);
	if (!$ok) $fail++;
	printf("%s  %-40s => %s（期待 %s）%s\n", $ok ? 'OK  ' : 'FAIL', var_export($c[0], TRUE), var_export($got, TRUE), var_export($c[2], TRUE), $c[3]);
}
// hint キー自体が無い
$got = Pointseries_model::has_hint_flag(array(), 'u23_filter');
if ($got !== FALSE) $fail++;
printf("%s  %-40s => %s（期待 false）hint キーなし\n", $got === FALSE ? 'OK  ' : 'FAIL', '(no key)', var_export($got, TRUE));

echo $fail === 0 ? "T1: ALL OK\n" : "T1: FAIL={$fail}\n";
exit($fail === 0 ? 0 : 1);
