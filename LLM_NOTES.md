# SW マップエディタ — 開発メモ（1.0 以降）

このリポジトリの `src/` が正本。`sw-stamp-editor.html` / `index.html` はビルドした完成品。
作業環境は消えることがあるので、**更新のたびに src とこのメモも一緒に push する**。

## 経緯
- 0.x のソースは作業環境ごと失われた（2026-12）。0.x の完成品（コミット 4118d1b）から復元したのが今の src。
  - 古い版のソース（約 1 万行）と字句を突き合わせて、名前とコメントの大半を戻した。`app_kS` のような `モジュール名_xx` の名前は、元の名前が分からなかったもの。
  - 復元した直後のビルドは、アプリ部分の字句の列が 0.x と一致することを確認した。
- 0.x の完成品は `/v0/`（ブランチ `v0.9`）に残してある。道路の記録（localStorage）と保存ファイルの形式は 0.x と同じ。

## ビルドとテスト
- `npm ci` → `npm run build`（dist/sw-stamp-editor.html）→ `sw-stamp-editor.html` と `index.html` にコピー。
- `npm test`：22 種類の合成地形で、穴・通り道の土・高架の埋没・NaN が 0 か。
- `SEED=… node tests/lab/real.mjs src/road.js <出力> <本数> <地形の .mesh …>`：実地形に乱数で引く。**坑門・高架をさわったら、種を変えて数回まわす**（合成地形だけでは見つからない欠陥が多い）。
- `gcc -O3 -march=native -ffast-math -o /tmp/render tests/lab/render.c -lm` → `python3 tests/lab/shots.py <出力> out.png 名前:カメラxyz,注視点xyz …` で絵にする。
- `python3 tests/browser.py <html> <rom の親> <png の頭>`：本物の画面で道路・線路の生成と取り消しを通す。

## ファイル
- app.js：画面・保存・鉄道やホームの配置（大きいまま。分割は未着手）
- road.js：計画（planRoad）・地上の地形（roadRun）・高架（bridgeRun）・交差点・書き出し
- tunnel.js：寸法・複線化（joinTunnel）・坑門まわりの地形（carveSpecs）・覆い（tunnelMesh）
- rail.js：線路・踏切・ホーム・駅／ terrain.js：スカルプト／ town.js：町／ gimmick.js：仕掛け／ llm.js：LLM 用の説明とブリッジ／ real.js・places.js・mapgeo.js・terrainio.js：実地形・地名・地図・入出力

## 高架とトンネルの地形（1.0 で直したこと）
- 高架が丘に当たる所は groundBuriedDeck で地上に切り替え、深ければトンネルになる。既存の高架につなぐ端は高架のまま。
- prm.autoBridge（m）：それより高い盛り土を高架に（bridgeDeepFill）。0 でしない。画面の既定はオフ。
- 坑門の格子は、始点側は s=0、終点側は s=L にそろえる（sLines）。端数は真ん中のマス。ずれると壁の線をまたぐマスが坑口をふさぐ。
- 格子の対角線は、マスの真ん中の本当の高さに近い向きを選ぶ（ギザギザ防止）。
- 大きな三角形は splitTouched で変えるところだけに分けてから外す（丸ごと外すと、張り直す範囲の外に穴が開く）。
- 近くに別のトンネルがあるときは、溝と斜面の範囲を limA / limB で止める。
- 急な面（崖）を切り取った所も格子で張り直す（steep）。
- roadRun：高架につながる端の先には、もとの地面の点を足して張る。張り残しは restore でもとの地形を切り出して戻す。

## 未対応
- 高架駅（elevated ホーム・下り階段・高架下駅舎）の試作コードは作業環境と一緒に失われた。作り直しが必要。
- 地上の線路が高さ 36 m 以上の谷を通るときの端の土の壁（autoBridge を使えば高架になる）。

## 1.1（2026-12-22）
- analyzeTerrain → mergeGroundPatches：坑門のまわりに張り直した地面が別の塊になっていると「岩」とみなして丸ごと撤去し、長い線を引いたときに近くの既存の坑門まわりに大穴が開いていた。真下に地面の無い塊は地面に入れる。
- 高架駅舎は「タイルに 1 つ」→「駅ごと」（findConcourse(tile, pl)：ホームから 60 m 以内）。
- drawTrack の exact:true：分岐のすぐ先の点も書いたとおりに通す（左右に開く分岐）。
- fixBleed：並んだ線路のあいだに残った草色の細い三角形も道床の色にする（fillBetweenTracks）。
- 点の高さ y は道床の高さ。RailPoint は道床 +0.5 m。既存の線路に寄せる区間は RailPoint − 0.5 を渡す。
- `tests/batch/run.py <html> <mod> <rom> <overlay> <ops.json> <png の頭>`：画面なしで MOD を開き、ops を順に実行して overlay に保存する。`tests/batch/izu/` は横須賀線・伊東線・伊豆急の線形（design.py）、部品（gen.py / build.py）、検査（check.py＝穴・つながり・勾配・半径、clear.py＝建築限界）。

## 1.2（2026-12-22）
- 架線：catenarySoup が柱に加えてトロリ線・ちょう架線・ハンガーも作る（wireLine）。overheadIndex が地形・ホームの三角形から頭上の高さを出し、トンネル・高架駅舎の下は天井吊り、柱はホームと隣の線路をよける。当たり判定は既定で無し（railPolesHit）。タイルの端は決まった高さにして、となりとつながる。
- 駅名：src/station.js。文字は canvas に描いて輪郭を三角形にする。pl.st = { name, kana, prev, next, color }。駅名標・高架駅舎と駅舎の看板・乗車位置の線に使う。小物 kind：vending / trash / led / clock。
- タイル連結のあとに loadPlatforms を待つ（最後に連結したタイルのホームが読めないことがあった）。
- `tests/batch/izu/`：finish.py（全駅の駅名・小物・全線の架線）、shore.py → dress.py（海岸の岩・岸壁・松・離岸堤・灯台、XML の id は swq_）、front.py（駅前広場・店・家、swf_）、holes.py（地形の小穴ふさぎ、swh_）、merge.py / apply.py（差し込む行を XML へ。既存の同じ id は消してから）。
- MOD へ書くとき：手元に無いタイルの XML は、必ず PC の今の XML を読んでから insert_*.json を merge する（丸ごと上書きしない）。
