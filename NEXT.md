2026-12-27T09:55:23Z
dca491ce

Motion People v4 の作業記録

- 変換、歩行と接触、衣装、出典を実装。実際の Body 4.0 パックが必要。導入は基準版 14677afe の motion-people-v3/README.md の重みと変換手順に従う。
- motion-people-v4 で make。GNM_DIR に変換済みパックのディレクトリを指定。OPENBLAS_NUM_THREADS=1 と OMP_NUM_THREADS=1 を設定。
- python3 -m unittest -v test_motion で回帰試験。python3 examine.py measurements.csv --jobs 3 で 3, 6, 20 秒の実測。エラーがあれば表示された動きの実装を修正後に再測定。
- python3 movies.py work/films --baseline <v3 のディレクトリ>、続いて python3 movies.py work/films で比較動画を再生成。手順、試験結果、比較画面、圧縮見本の仕上げが残っている。
