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

## 1.3（2026-12-22）

- 高架の上の線路は、柱を地面からではなく桁の横（レール −1.2 m）に腕で付ける（レールと地面の差が 4.6 m を超えるとき）。
- `drawTrack` の `double` は中心線を吸着させない。前の区間の両側の線路の端とは自動でつながる。区切りは高架の上に置くこと（トンネルや切り通しの中で区切ると、坑口の面が次の区間の線路をふさぐ）。
- `window.__swExtraPlat(x, z)`：外で作ったホームを柱のよけ先に加えるための口。`putText` も外に出した（字形の書き出し用）。
- 新幹線・川・橋・森の作り方は `tests/batch/shin/`。順番：`carve.py`（川）→ `sroute.py`（線形）→ `sgen.py`（線路の仕事の列）→ `poles.py` → `stn.py`（高架駅）→ `bridge.py`（既存線の橋）→ `full2.sh`（駅前・海岸・穴・森）→ `clear.py` / `clear3.py`（車両限界の検査）。
- **直した不具合**：`identifyTerrain` が `_r<数字>` の地形しか見つけられず、36 進の時刻で保存した大きいタイル（65,520 頂点超）を開くと 2 枚目以降の地形メッシュを取りこぼしていた（保存すると古い断片が残り、当たり判定からも抜ける）。`_r[0-9a-z]+` に統一。
- 検査の道具（`tests/batch/shin/`）：`ray.py`（線路に沿って車両の断面を走らせ、縦の壁も見つける。水平な面しか見ない `clear.py` では坑口をふさぐ壁を見逃した）、`pierce.py`（架線柱がフェンス・屋根・ホームに刺さっていないか）、`audit.py`（高架駅の部品どうしの重なり）、`restore.py`（新しい線を引いて消えた既存の構造物を戻す）、`cut.py`（線路をふさぐ地形の壁を切る・裏返った内張りを直す）、`sleeve.py`（坑口と内張りのすき間をふさぐ）、`final.py`（XML・参照・頂点数）。
- 既存のトンネルのそばに新しいトンネルを掘ると、既存の内張りが消えることがある（18_6・19_6）。引いたあとは必ず `restore.py` と `ray.py` を回す。エディタ側の対策は未着手。

## 1.4（2026-12-23）
- 分岐の重なりすぎの検出（rail.js `flatBranches`）：drawTrack / 線路モードで引いたあと、分岐の 2 本が 30 m を超えて 1 m 以内に重なっていたら、状態表示と戻り値の `warnings` で知らせる。横須賀線の分岐がこれで崩れていた（`tests/batch/shin/junction2.py` で引き直し）。
- MOD「izu」の道路・街・川（`tests/batch/` の下）
  - `road/`：東名・名神＋明石海峡大橋＋淡路ループ、各駅からの一般道。`all.sh`（local → prof → cut → mesh）。`cut.py` は out4 の地形を切るので、控え（out4_r1）から毎回やり直す。浅い所（土かぶり 8.5 m 未満）は筒にせず切り通し。`drive.py <out>` で全車線に車の高さの線を飛ばして当たる物を探す。
  - `rivers/`：川の延長。`route.py`（谷を選ぶ）→ `extend.py`（海面の高さの区間 → 段々の瀬）。
  - `town/`：`kit.py`（軽い建物）・`land.py`（駅ごとの目印）・`town.py`（通りの升目、坂の町、道路沿い、田畑、マリーナの場所さがし）・`play.py`（作業台）・`pave.py`（市街地の地面の色）。滑走路の延長線上には高い物を置かない（`tallok`）。
  - `finish/full2.sh` が全部をまとめて out5 を作る。順番：橋・湖・川の橋脚・道路・駅前・街・遊ぶ設備・海岸・穴ふさぎ・森・舗装の色。
  - 考え方：**船・車・飛行機・電車で遊んで楽しいこと**が一番。当たり判定は要る所だけ（電線・電柱・木・看板には付けない）、作業台を置く、橋の下と滑走路の先を空ける。

## 1.5（2026-12-23）
- 線路のメッシュを約 1/3 に（`railAlong`）：まっすぐな所のレールは弦からのずれ 7 mm・長さ 16 m まで 1 本にまとめ、レールの底と頭の下は張らず、枕木は 26 → 18 三角形。見た目は同じ。前の版で作った線路は `tests/batch/finish/light.py <overlay>` で同じだけ軽くできる（余ったメッシュの行は XML から消す）。
- ゲーム内の地図に道路の線を足すのは `tests/batch/road/mapline.py`（rebuildMaps のあとに 1 回だけ）。

## 1.5 のあとの MOD 作業（2026-12-23 昼）：中央線・篠ノ井線・中央道・諏訪湖・伊豆の道
- `tests/batch/chuo/`：内陸のタイル（地形だけの MOD タイル）に線路を引く手順。`lines.py`（手で決めた折れ点＋`dp1.vdp`＝高さ×勾配の動的計画でトンネル・切り通し・高架を費用で選ぶ）→ `suwa.py`（諏訪湖を海面まで掘り下げ、鉄道と町の段を残す）→ `ops.py`（drawTrack の仕事に分割）→ `sta.py`（分岐・側線・渡り線・駅）→ `names.py`（駅名標）。
- **ホームの番号**：同じタイルに前からホームがあると番号がずれる。`sta.py` の `pack` のように、開いたときの `E.state.platforms.length` を足すこと。
- `road/vdp.py`：山道・高速の縦断も同じ動的計画。トンネルは中心の土かぶりが 7.2 m を超える所だけ（浅いと筒が地面から出る）。
- `road/izu.py`：伊豆の道は「国道135号を海沿いの 1 本」「伊豆スカイラインを尾根の背骨（2 車線）」「駅前は短い取り付けだけ」。自動の最短経路にまかせると、駅ごとに別々の道ができて絡まる。
- 島ホームの外側にもう 1 組の線路があるときは、`concOut+` / `concFar+` で駅舎を外へ伸ばしてから出口の階段を付ける。

## MOD 作業（2026-12-23 午後）：線路と道路の品質・小田原・SA と飛び先
- **線路のゆがみ**：原因は drawTrack の区切りを曲線の上に置いたこと。`chuo/ops.py cuts()` は直線でしか区切らない。残りは `finish/relay.py`（全線の点を最小二乗でなめらかにし、レールを作り直す）で取る。測るのは `finish/quality.py`（半径 65 m 未満の折れ、勾配の折れ、蛇行）。
- drawTrack の `snap:"start"/"ends"` は既存の点に吸い付くので、すぐ先（11 m 以内）に次の点があると後ろへ戻る形になり「自分自身と交差」になる。`sta.py trim()` のように落とす。
- 仕事のファイル（/tmp/r*.json）は作り直す前に必ず消す。前回の残りが混ざると旧線が重なって引かれる。
- **道路の段差**：`road/gap.py` が実際のメッシュの高さで全線の継ぎ目を測る。合流部は `mesh.py` の `prep_joints`／`P3`／`corners`：枝道を相手の縁で切り、相手の路面の傾きにねじって合わせ、角を丸める。
- 小田原の新幹線駅：`shin/oda.py`（R500 のカーブ 1 つを 2 つに分けて直線を作る）→ `oda2.py`（旧線の高架を色で見分けて外し、引き直す）→ `finish/weld.py`。
- SA・駐車場：`road/pasel.py`（場所を選ぶ）→ `cut.py`（整地）→ `mesh.py`（`pa.py`）。街づくりは敷地を避ける（`town.py` の `_lp`）。
- 飛び先：`town/markers.py`。`marker_type="5"`＝出現地点、`marker_type="13" string_data icon`＝地図の名前。全部の作業台のそばに付ける。**ゲームの中での動作は未確認**（買えるタイルは買うまで飛べない可能性がある）。
- 全体の順番：remake.sh → after.sh → stn.py → local/prof → pasel → cut → mesh → 架線柱 → full2 → markers → 地図 → 検査。
