# ほるほるトレジャー 改造ガイド

`main.py` 1ファイル構成です。上から順に、

**Tunables（画面・サウンド番号）→ Layout（たてむき 180×320 のレイアウト）→ 物理 → Balance → MML → フォント → スプライト → 保存・入力・パーティクル・Ball → `Game` クラス → `main()`**

のならびです。

## よくある調整

### 配当・ボール料金・おこづかい（`Balance` セクション）

```python
START_MEDALS = 30         # はじめに もっているメダル
BALL_COST = 1             # ボール1この 料金
ALLOWANCE = 10            # メダルが 0に なったときの おこづかい
ALLOW_DELAY = 0.8         # おこづかいが でるまでの 秒数
CLEAR_TIME = 2.8          # ステージクリア演出の 秒数
SPARKLE_PERIOD = 2.6      # かくれた おたからが キラッと ひかる 間隔
SPARKLE_TIME = 0.46       # ひかって いる 時間
TREASURE_VALUE = {"coin": 1, "gem": 3, "bag": 5, "chest": 10}
TREASURE_COLS = (2, 11)   # おたからを うめても よい 列（0..13）
TREASURE_ROWS = (2, 15)   # おたからを うめても よい 行（0..16）
```

- ステージごとの おたからの かず：`treasure_counts(stage)`
  - `coin`: `5 + min(3, (s-1)//2)`、`gem`: `2 + min(3, s//3)`、`bag`: `1 + min(2, s//4)`、`chest`: `1 + min(2, s//6)`
- まぐまの かず：`magma_count(stage)`（1〜2 で 1こ、3〜6 で 2こ、7いこう で 3こ）
- クリアボーナス：`stage_bonus(stage)`（`5 + stage`）
- ちかいの テーマ：`stage_theme(stage)`（`(stage - 1) % 4`）
- まぐまセーブ時間：`MAGMA_GRACE`（1.3秒）

バランスを変えたら `tests/test_sim.py` の `BotBalanceTests`（かんたんなボットが ちかい1を クリアして プラス収支に なるか）を 確認してください。

### 物理を かえる（`Ball physics`）

```python
BALL_R = 5.0        # ボール 半径
PEG_R = 3.2         # ピン 当たり判定 半径（見た目は 3px）
BALL_START_Y = 28.0
GRAVITY = 220.0     # 重力
PEG_REST = 0.55     # ピンでの 反発
PEG_FRICTION = 0.97
PEG_KICK = 8.0      # ピンに あたったときの ランダムな 横ゆれ
WALL_REST = 0.58
MAX_SPEED = 200.0
SUBSTEPS = 4        # 1フレームの 分割数（トンネリング対策）
MAX_BALL_AGE = 9.0  # これを こえたら 強制的に スロットへ
DIG_RADIUS = 14.0   # 掘る 半径（セル中心が この円の なかなら 掘る）
MAX_BALLS = 3       # いちどに フィールドに おける ボールの かず
```

- ピンの いちは `_make_pegs()`（たて 8列、20/48/… と 34/62/… の 交互 配置、計44本）。増減・いち変更は ここ。
- 掘り判定は `Game._dig_around()`、ピン反射は `Game._step_ball()`。
- 物理を 大きく かえたら、`tests/test_sim.py` の `PhysicsTests` と `BotBalanceTests` を まわして、**1球の ころがり時間（目安 3〜7秒）・掘る わりあい（目安 15〜25%）・クリアまでの 球数（目安 8〜15球）** を 見直してください。標準構成では 平均 約4.4秒・約23%・ちかい1で 5〜13球（ボット）です。

### レイアウトを かえる（`Layout`）

たてむき **180×320**。主な数値：

| 名前 | 値 | 意味 |
| --- | --- | --- |
| `HUD_H` | 22 | 上のHUDの 高さ |
| `FIELD_X/Y/W/H` | 6, 22, 168, 230 | フィールド（レール＋土＋スロット） |
| `CELL` / `COLS` / `ROWS` | 12 / 14 / 17 | 土ブロックの 大きさと かず（`COLS*CELL == FIELD_W`） |
| `DIRT_Y0` | 32 | 土の はじまり（上 10px は レール） |
| `SLOT_Y` / `SLOT_H` | 236 / 16 | スロットの 上端と 高さ |
| `SLOT_X0` / `SLOT_W` / `NSLOTS` | 6 / 28 / 6 | スロットの いちと かず |
| `COLLECT_BTN` | (10, 285, 160, 30) | 大きな「とる！」ボタン |

- ブロックを さらに 大きくしたい：`CELL` を 13〜15 に すると `COLS*CELL` が `FIELD_W` を こえます。`FIELD_W` を 168 のままなら `COLS = FIELD_W // CELL` に あわせ、`ROWS` と `FIELD_H`・`SLOT_Y`・`FIELD_BOTTOM`・`COLLECT_BTN` の たて位置も セットで 調整します。
- `SLOT_X0 + SLOT_W * NSLOTS == FIELD_RIGHT` を まもると スロットが きれいに ならびます。
- HUD の メダル／ふくろの 数字は 5けた いじょうで `12.3万` のように ちぢみます（`fmt_num`）。

### おたからを ふやす・かえる

1. `TREASURE_VALUE` に 追加（例：`"crown": 20`）。
2. `treasure_counts()` に かずを 追加。
3. `SPRITE_ART` に 8×8 の スプライトを 追加（`SPRITE_ART["crown"] = (...)`, `PALETTE_CHARS` の 文字を 使う）。
4. `Game._find_treasure()` の 効果音の ぶんき（`kind == ...`）に 追加。
5. `tests/test_sim.py` の ちかい1の 内訳（`26` など）を 更新。

フォントは ソースに 出てくる 文字を 自動で あつめます。新しい ひらがな・カタカナを つかったら、かならず

```sh
python3 scripts/subset_font.py
```

を 実行して `assets/horuhoru_j10.bdf` を 作りなおしてください（テスト `FontAndAssetTests` が かけを 見つけます）。

### 大きな文字（ロゴ・ボタン・バナー）

2倍表示の 文字は `BIG_GLYPHS` に 10×11 の ビットマップを 埋め込んで います。追加したい 文字が あるとき：

```sh
python3 scripts/subset_font.py --big "ほるトレジャー…（つかう文字ぜんぶ）"
```

で Python リテラルを 出力し、`BIG_GLYPHS = { ... }` を 置きかえます。
`draw_big_text(x, y, s, col, outline=..., shadow=..., align="center")` で 描画。
`Game._draw_collect_button()` の「とる！」と ロゴ・バナー・大きな ボタンが これです。

### テーマ（`THEMES`）

4つの ちかい テーマの タプル。`(stage - 1) % 4` で えらばれます。

```python
{
  "name": "つち",
  "dirt": BROWN, "dark": MAROON, "light": CREAM, "edge": YELLOW,  # 土ブロックと 縁
  "bg": (MAROON, PURPLE, NAVY),  # ほったあとの 背景（上・中・下の3たい）
  "bg_dot": SLATE,               # 背景の かざり・セーフスロットの ふち
  "rail": NAVY,                  # レールの いろ
  "peg": GRAY, "peg_in": LGRAY,  # ピンの いろ
  "crumb": (MAROON, YELLOW),     # 掘ったときの つぶの いろ（2色）
}
```

`THEMES` の かずを ふやすと `stage_theme()` が 自動で ぐるぐる まわします。

### 音を かえる・ふやす

- BGM：`BGM_MML[BGM_LEAD]`（4オクターブめやす、8分音符64こ＝8小節）と `BGM_MML[BGM_BASS]`（O2、同じ長さ）。`pyxel.musics[0].set([BGM_LEAD], [BGM_BASS])` で ch0〜1に ながれます。
- 効果音：`SFX_MML` の 辞書。番号は 冒頭の `SND_* = 10..26`。ch2（小さい音：ピン・コイン・ドロップなど）と ch3（大きい音：ジェム・とる・クリアなど）を つかいわけています。
- MML は かならず 実際の Pyxel で パースできるか 確認（`pyxel.sounds[n].mml(text)`）。テンポ `T`、音色 `@0`〜`@3`、音量 `V`、オクターブ `O4`、`>` `＜`、休符 `R`、長さ `8/16/32` など。

### タイトル・チュートリアル・ポーズの 配置

- タイトル：`_draw_title()`。ロゴは 2だん（「ほるほる」y=14、「トレジャー」y=42）。スタートボタンは `TITLE_START_BTN`、あそびかたボタンは `TITLE_HOWTO_BTN`、サウンドは `TITLE_SOUND_BTN`。地面の イラストは `_draw_title()` の なかの 座標リスト。
- チュートリアル：`_draw_tutorial()` と `_draw_tutorial_card()`。カード3まい（`TUTORIAL_CARD_YS = (42, 106, 170)`、高さ 60）。文章は 1行あたり **114px**（かな約11文字）に おさめる。OKボタンは `TUTORIAL_OK_BTN`。
- ポーズ：`_draw_pause()`。パネル (12, 44, 156, 220)、ボタンは `PAUSE_*_BTN`。
- 画面の クリック判定は `_update_title()` / `_update_tutorial()` / `_update_pause()` / `_update_play()`。あたらしいボタンを 足すときは 描画と 判定の 両方に 追加します。

### 保存

- キー：`SAVE_KEY = "horu_horu_treasure_v1"`（ブラウザは `localStorage`、デスクトップは `horu_horu_treasure_save.json`）。
- 項目：`medals / stage / best_stage / sound_on / tutorial_seen / stats`。
- `stats`: `balls, treasures, collected, lost, clears, bonus, allowances, play_time`。
- ステージの とちゅう経過（`dig`・`pot`・`balls`）は 保存しません。読み込み時は `gen_stage(stage)` で その ちかいを 最初から つくります。
- 形を かえたら `SAVE_KEY` の 数字を あげるか、`_load_state()` で 移行して ください。

## テスト

```sh
python3 tests/test_sim.py
```

- `tests/fake_pyxel.py` が 描画・サウンド・入力・`Image`・`Font` を 記録する 偽 `pyxel`。
- UI操作は `Game.update(DT, Inp(...))` で 直接テストできます（`Inp(px, py, pressed=True)` で クリック、`Inp(confirm=True)` で Space/Enter、`Inp(cancel=True)` で Esc）。
- `BotBalanceTests` は かんたんなボットで ちかい1を 実際に クリアさせ、球数と 収支を 見ます（物理や バランスを 変えたときの 回帰テスト）。
- 86件 すべて 通ることを 確認してから コミットしてください。

## Web ビルド

```sh
bash scripts/build_web.sh
```

- `pyxel package` で `main.py` と `assets/`（BDFフォント）を `.pyxapp` に まとめ、`pyxel app2html` で 1枚の HTML に 埋め込みます。
- そのあと `scripts/build_web.sh` が 次を 追加します：仮想ゲームパッド無効化／全画面ボタン（`lockPortrait()`、`orientation: portrait` マニフェスト）／横向きのときの「たてむきに してね」案内／読み込み画面／`sw.js`（オフラインキャッシュ、BDF と `main.py` の ハッシュで バージョン管理）／`scripts/make_icons.py` による アイコンと manifest.json。
- アイコンの 絵は `scripts/make_icons.py` の `DRAW_ICON()`（32×32 の ピクセル格子）を 編集。
- ビルドしたら、実ブラウザ（Chrome など）で タップ操作・フォント表示・セーブ（`localStorage["horu_horu_treasure_v1"]`）を 確認しましょう。
