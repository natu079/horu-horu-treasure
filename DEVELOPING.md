# ほるほるトレジャー 改造ガイド

`main.py` 1ファイル構成です。上から順に、

**Tunables（画面・サウンド番号）→ Layout（たてむき 180×320 のレイアウト）→ 物理 → Balance → MML → フォント → スプライト → 保存・入力・パーティクル・Ball → `Game` クラス → `main()`**

のならびです。

`Game` の あそびの しゅるいは 2つの じょうたいで あらわします：

- `screen`: `"title"` / `"tutorial"` / `"play"` / `"pause"` / `"boost"`（ブーストのおみせ）/ `"capsule"`（カプセルトイ）
- `mode`（`screen == "play"` の とき）: `"stage"`（ふつうの ちかい）/ `"jp"`（JPチャレンジ）

**ラウンド（ステージ）の ルール**：1ステージ ＝ 1ラウンドです。

- **「とる！」は ボールが おちつくまで おせません**：`collect()` は `self.balls` が 空でないと 0を かえして 拒否（`_draw_collect_button()` も おなじ）。ボールが あなで しずみきる（`NORMAL_SINK`）と `balls` が 空に なります。
- 「とる！」（`collect()`）を おすと、その ラウンドは **即終了**（`clear_t = CLEAR_TIME` の バナー）。ぜんぶの おたからを あつめていた ときだけ ステージクリア＋ボーナス、とちゅうなら「おたからゲット！」（ボーナスなし）。
- **まぐまは ゆうよなし**：`_capture_ball()` で まぐまの スロットに 入った ボールは その場で `_finish_magma()`（「おしい！」バナー、`clear_t = CLEAR_TIME`）。`MAGMA_GRACE` と `Ball.state == "magma"` は ありません。`mode == "stage"` で `pot == 0` の ときだけ セーフ（`_finish_magma()` の else、ラウンドは つづく）。JPでは `pot == 0` でも ラウンド終了。
- バナーが おわると `_next_stage()` → `_after_bonus()` が **① JPチャレンジ（`jp_ready()`）→ ② つぎの ちかい（`_advance_to_next_stage()`）** を じゅんに さばきます。
- **タイトルの タップよけ**：`title_guard`（`TITLE_GUARD_TIME = 0.6` 秒）。`to_title()`・`finish_tutorial()` で タイトルに 入る たびに セットし、`_update_title()` は `title_guard > 0` の あいだ 入力を すてます。ガード中に タップが あると `TITLE_TAP_HOLD = 0.35` 秒 まで のばすので、れんぞくタップでは はじまりません（`TITLE_GUARD_TIME` 以上 手を とめると つぎの タップで はじまる）。
- **プレイ中から タイトルへ**：`HOME_BTN`（下バーの いえアイコン）→ `to_title()`。ポーズの「タイトルへ」も おなじ。
- **ラウンドは もちこしません**：`_advance_to_next_stage()` が `gen_stage(stage + 1)` で あたらしい 土・おたから・まぐまを つくります（`dig`・`pot`・`balls` は リセット）。`gen_stage()` / `gen_jp_stage()` は `clear_t` も 0に もどします。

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
# おたからは 複数ブロック！ すべて ほると ゲットできる
TREASURE_SIZES = {"coin": (2, 1), "gem": (2, 2), "bag": (2, 2), "chest": (3, 2)}
TREASURE_SCALE = {"coin": 1.5, "gem": 3.0, "bag": 3.0, "chest": 3.0}
TREASURE_COLS = (2, 11)   # おたからを うめても よい 列（0..13）
TREASURE_ROWS = (2, 15)   # おたからを うめても よい 行（0..16）
```

- ステージごとの おたからの かず：`treasure_counts(stage)`
  - `coin`: `5 + min(3, (s-1)//2)`、`gem`: `2 + min(3, s//3)`、`bag`: `1 + min(2, s//4)`、`chest`: `1 + min(2, s//6)`
- まぐまの かず：`magma_count(stage)`（1〜2 で 1こ、3いこう で 2こ。ラウンドが すぐ おわる ルールなので さいだい2こ）
- クリアボーナス：`stage_bonus(stage)`（`5 + stage`）
- ちかいの テーマ：`stage_theme(stage)`（`(stage - 1) % 4`）
- まぐま：`_capture_ball()` で 即 `_finish_magma()`（ゆうよ なし）。`NORMAL_SINK = 0.30` は セーフな あなに おちた ボールが しずむまでの 秒数
- タイトル：`TITLE_GUARD_TIME = 0.60`（タイトルが でてから タップを うけつけない 秒数）、`TITLE_TAP_HOLD = 0.35`（ガード中の タップで のばす 秒数）

### JPチャレンジ（`Balance` セクション）

```python
JP_MAX = 2000               # ほった 土ブロックの かずで たまる JPゲージの 最大（1ブロック＝1）
JP_MULT_MAX = 8             # ダブルアップの 上限（×2 → ×4 → ×8）
JP_BONUS = 30               # JPチャレンジ クリアの ボーナス
JP_TREASURE_COUNTS = (("coin", 4), ("gem", 4), ("bag", 4), ("chest", 4))  # = 76まい
JP_COLS = (2, 11)           # JPの おたからを うめる 列（0..13）
JP_ROWS = (2, 14)           # JPの おたからを うめる 行（0..16）
```

- JPゲージは **土ブロックを 1つ ほるごとに 1**、`_dig_around()` → `_charge_jp(1)` で たまります。`mode == "stage"` の ときだけ たまり、JPチャレンジ中では たまりません。`collect()`（「とる！」）では たまりません。1ステージで だいたい 40〜110ブロック ほど ほれるので `JP_MAX = 2000` は **20ステージ 前後** の ペース。
- ゲージが `JP_MAX` に とどくと「JPチャレンジ かいほう！」の おしらせが 出て `jp_ready()` が 真。つぎの ラウンドが おわって バナーが おわると `_next_stage()` → `_after_bonus()` が よばれ、`start_jp()` → `gen_jp_stage()` で JPチャレンジに 入ります。
- **JPは ダブルアップ**：`gen_jp_stage()` は `magma = ()`・`jp_mult = 1` で はじまり、ボール無料（`ball_cost()` が 0）、16こ・64ブロック（76まい）の おたから。
  - セーフな あな（または まぐまガードの ボール）に おちると `_capture_ball()` → `_jp_safe_landing(slot)`：**おちた スロットを `magma` に くわえ**、`pot *= 2`・`jp_mult = min(JP_MULT_MAX, jp_mult * 2)`。メッセージは `"ダブルアップ！ ×2"`（上限で `"ダブルアップ MAX ×8"`）、下バーは `"ダブルアップ ×%d"`、サウンドは `SND_JP_READY`。
  - まぐまに おちると `_finish_magma()` で **即「おしい！」**（`pot` は ロスト、`jp_gauge = 0`、`pot == 0` でも 終了）。そのまま つぎの ちかいへ。
  - `collect()` で ラウンド終了。ぜんぶ あつめて おすと `JP_BONUS` と `stats["jp_clears"]`、とちゅうで おすと ボーナスなし。どちらでも `jp_gauge = 0`。バナーの 文字は `clear_title`（大きな 文字）と `clear_sub`（小さい 文字：`"JPボーナス +30"` / `"メダル +12"` / `"ボーナス +6"` / `"おたからが とばされた！"` / `"また ちょうせんしてね！"`）に 入れます（`_draw_clear_banner()` が つかう）。
  - おたからの かち（`_find_treasure()`）は 倍率を かけません（ポット全体を 着地時に 2ばいする）。
  - JPの 倍率・まぐまは セーブしません（JPの とちゅうは 保存しない）。
- クリア後の ながれは `_next_stage()` → `_after_bonus()` に まとめて あります：**① JPゲージが 満タンなら JPチャレンジ → ② つぎの ちかい（`_advance_to_next_stage()`）**。ミニゲームは ありません（`CATCH_*` / `CHEST_*` / `MINI_*` の定数と `_update_minigame()` などは 削除済み）。
- こうげき力・ごほうびを かえたら `tests/test_sim.py` の `JPGaugeTests` / `JPChallengeTests` も あわせて 見なおしてください。

バランスを変えたら `tests/test_sim.py` の `BotBalanceTests`（かんたんなボットが ちかい1を クリアして プラス収支に なるか）を 確認してください。

### ブーストと カプセルトイ（メダルの つかいみち）

```python
BOOST_POWER_COST = 5        # パワフルボール: つぎの 1だまだけ ほる はんいが ひろい
BOOST_GUARD_COST = 3        # まぐまガード: つぎの 1だまだけ まぐまが セーフ
BOOST_DIG_RADIUS = 30.0     # パワフルボールの ときの 掘る 半径（ふつうは DIG_RADIUS=18.5）
CAPSULE_COST = 10           # カプセルトイ 1かいの メダル
HATS = (                    # カプセルトイの 景品（0 は「なし」なので 景品は 1〜6）
    ("none", "なし"),
    ("red", "あかい ぼうし"),
    ("straw", "むぎわら ぼうし"),
    ("blue", "みずいろ ぼうし"),
    ("crown", "おうさま かんむり"),
    ("flower", "はなかざり"),
    ("green", "みどり ぼうし"),
)
```

- **ブースト**は 画面下の アイコンボタン `BOOST_BTN`（`_draw_bottombar()` の JPゲージの みぎ、30×15）を おすと `open_boost()` で `screen="boost"` に なり、`_draw_boost()` の おみせが ひらきます（ポーズと 同じく ゲームは とまります）。ボタンの アイコンは `ic_boost`（いなずま・ふだん）／`ic_power`（パワフルボール）／`ic_guard`（まぐまガード）で、両方 セットずみなら 2つ ならべて ひょうじします（`SPRITE_ART`、11×11）。おみせの カードも `_draw_boost_card()` が 左に アイコン、右に 2行の 文字を 描きます。`buy_boost("power" | "guard")` が メダルを へらして `boost_power` / `boost_guard` を 立てます。`drop_ball()` が つぎの ボールを つくるときに `Ball.power` / `Ball.guard` へ うつし、フラグを おろします（1球だけ 有効）。
  - `Ball.power`: `_step_ball()` → `_dig_around(b.x, b.y, BOOST_DIG_RADIUS)`。`_dig_around()` は 半径から `span = int(radius // CELL) + 1` を もとめて セルを しらべます。
  - `Ball.guard`: `_capture_ball()` で まぐまの スロットでも `state="normal"` に して セーフ（ミントの きらきら＋`SND_SAFE`）。JPで つかえば `_jp_safe_landing()` も よばれて ダブルアップできます。
  - ブーストは ボールを おとすまで ラウンド／ちかいを またいで のこります（`gen_stage()` は フラグを さわりません）。`to_title()` で 両方 False に もどします。ヒントは `_boost_hint()`、ボール／バケツの わっかは `_draw_field()`、ゲージの よこに ボタンが あります。
- **カプセルトイ**は タイトルの `TITLE_CAPSULE_BTN` → `open_capsule()` で `screen="capsule"`、`_draw_capsule()` で ひょうじします。`draw_capsule()` は まだ もっていない ぼうし（`capsule_left()`）から ランダムに 1つ あたえ、`hats` に くわえて `hat` に セットします（ダブりなし・ぜんぶ もっている ときは メダルを とりません・メダル 不足も とりません）。`equip_hat(id)` で きせかえ（`0` で はずす）。`capsule_tile_rect(i)` が 0 から 6 の コレクションの マス。
  - ぼうしの ドット絵は `HAT_ART`（16×7、16進 ではなく ASCII アート、`SPRITE_ART["hat_"+name]` に とうろく）。モールの 描画は `_draw_mole(mood, x, y, hat=None)` が `mole_*` の うえに かさねます。
  - `hats`（set）と `hat`（int）は セーブに ふくまれます。`_load_state()` は 1〜6 の 整数だけを `hats` に いれ、`hat` が もっていない ものなら 0 に もどします。
  - 新しい ぼうしを ふやすときは `HATS` と `HAT_ART` に 追加（コレクションは 3れつ ならびなので 7こ いじょうに なるなら レイアウトも 見なおし）。テストは `CapsuleTests`。
- ブーストの こうか・ねだんは `tests/test_sim.py` の `BoostTests`、カプセルは `CapsuleTests` を 見なおしてください。

### 物理を かえる（`Ball physics`）

```python
BALL_R = 6.5        # ボール 半径（大きめ）
PEG_R = 3.2         # ピン 当たり判定 半径（見た目は 3px）
BALL_START_Y = 36.0 # 大きな バケツの そこ から
GRAVITY = 240.0     # 重力
PEG_REST = 0.50     # ピンでの 反発
PEG_FRICTION = 0.97
PEG_KICK = 8.0      # ピンに あたったときの ランダムな 横ゆれ
WALL_REST = 0.55
MAX_SPEED = 200.0
SUBSTEPS = 4        # 1フレームの 分割数（トンネリング対策）
MAX_BALL_AGE = 9.0  # これを こえたら 強制的に スロットへ
DIG_RADIUS = 18.5   # 掘る 半径（セル中心が この円の なかなら 掘る）
MAX_BALLS = 1       # ボールは 1こずつ（ころがっている あいだは つぎを おとせない）
```

- ピンの いちは `_make_pegs()`：たて 7列（62, 88, …, 218）、横は 約37px 間隔で 5本／4本の こうご（計32本）。上を 1行 へらした ぶん、ピンの たて位置も +12px ずれています。ボールを 大きくしたぶん、ピンを まばらにして ピンボールのように はねつづけるのを ふせいでいます。
- 左右のはしの ピン（`x=16` と `x=164`、たて 4本ずつ）は **壁ガード**：バケツを レールの はし（`launcher_x=18` / `162`）で おとしても、そのまま 壁ぞいに おちず フィールドの なかへ はねかえります。`PEGS` の いちを かえる ときは この ガードを のこしてください（`GeometryAndBalanceTests.test_wall_guard_pegs_block_edge_slips` と `PhysicsTests.test_edge_drops_bounce_in_and_dig_plenty` が 確認します）。
- ボールの 見た目は `_draw_field()` の `pyxel.circ(bx, by, 7, NAVY)` / `circ(6, WHITE)`。`BALL_R` を かえるなら 描画の 半径・`SLOT_W`（あなの ひろさ）・ピン間隔も いっしょに 見なおします。
- 掘り判定は `Game._dig_around()`、ピン反射は `Game._step_ball()`。
- 物理を 大きく かえたら、`tests/test_sim.py` の `PhysicsTests` と `BotBalanceTests` を まわして、**1球の ころがり時間（目安 3〜7秒）・掘る わりあい（目安 20〜35%）・1ラウンドの 球数（目安 1〜4球）** を 見直してください。標準構成では 平均 約4.3秒・約30%（はしから おとしても 同じくらい）・ボットの 1ラウンドは 1〜2球 ていど（`とる！` の めやす `pot >= 5`、まぐまは ゆうよなしなので ときどき「おしい！」に なる）です。

### レイアウトを かえる（`Layout`）

たてむき **180×320**。主な数値：

| 名前 | 値 | 意味 |
| --- | --- | --- |
| `HUD_H` | 22 | 上のHUDの 高さ |
| `FIELD_X/Y/W/H` | 6, 22, 168, 230 | フィールド（レール＋土＋スロット） |
| `CELL` / `COLS` / `ROWS` | 12 / 14 / 16 | 土ブロックの 大きさと かず（`COLS*CELL == FIELD_W`、`ROWS*CELL = 192`） |
| `DIRT_Y0` | 44 | 土の はじまり（上 22px は バケツの レール） |
| `SLOT_Y` / `SLOT_H` | 236 / 16 | スロットの 上端と 高さ |
| `SLOT_X0` / `SLOT_W` / `NSLOTS` | 6 / 28 / 6 | スロットの いちと かず |
| `COLLECT_BTN` | (10, 285, 160, 30) | 大きな「とる！」ボタン |
| `LAUNCH_MARGIN` / `LAUNCH_SPEED` | 18 / 96.0 | バケツ（34px 巾）が レールの はしで とまる 余白と、じどうで 左右に うごく はやさ（px/秒） |

- ブロックを さらに 大きくしたい：`CELL` を 13〜15 に すると `COLS*CELL` が `FIELD_W` を こえます。`FIELD_W` を 168 のままなら `COLS = FIELD_W // CELL` に あわせ、`ROWS` と `FIELD_H`・`SLOT_Y`・`FIELD_BOTTOM`・`COLLECT_BTN` の たて位置も セットで 調整します。
- `SLOT_X0 + SLOT_W * NSLOTS == FIELD_RIGHT` を まもると スロットが きれいに ならびます。
- HUD の メダル／ふくろの 数字は 5けた いじょうで `12.3万` のように ちぢみます（`fmt_num`）。

### おたからを ふやす・かえる

おたからは **複数ブロック**（`TREASURE_SIZES[kind] = (w, h)` マス）に かくれており、`_pack_layout()` が 大きい おたからから じゅんに 重ならないよう ならべます。`_fill_field()` が 各マスを `treasure_at` に とうろくし、`_dig_around()` が **その おたからの 全マスが `dig` に 入ったか** を しらべて `_find_treasure()` を よびます。描画は `_draw_treasure()`（`TREASURE_SCALE` の 倍率で 8×8 アートを 拡大）を、まだ ぜんぶ ひらいていない おたからは 掘ったセルの かたちに `pyxel.clip()` で 切りぬいて 見せています。

1. `TREASURE_VALUE` に 追加（例：`"crown": 20`）。`TREASURE_SIZES`（マス数）と `TREASURE_SCALE`（見た目の 倍率。`8 * scale <= w * CELL` かつ `<= h * CELL`）も 追加。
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

2倍表示の 文字は `BIG_GLYPHS` に 10×11 の ビットマップを 埋め込んで います（`カプセル`・`ブースト` 用の `カ` `プ` `セ` `ル` `ブ` も 入っています）。追加したい 文字が あるとき：

```sh
python3 scripts/subset_font.py --big "ほるトレジャースタートわかった！つづけるステージクリアあそびかたひとやすみとだいせいこうおしまりらゲッ"
```

で Python リテラルを 出力し、`BIG_GLYPHS = { ... }` を 置きかえます。
`draw_big_text(x, y, s, col, outline=..., shadow=..., align="center")` で 描画。
`Game._draw_collect_button()` の「とる！」と ロゴ・バナー・大きな ボタンが これです。
バナーの 大きな 文字は `collect()` / `_finish_magma()` が セットする `clear_title` と `clear_sub`（ふつうは「ステージクリア！」、JPは「だいせいこう！」、とちゅうの とる！は「おたからゲット！」、まぐま失敗は「おしい！」）。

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

`THEMES` の かずを ふやすと `stage_theme()` が 自動で ぐるぐる まわします（`NORMAL_THEME_COUNT = 4` で 4つめ までが ノーマル、5つめ `JP_THEME` は JPチャレンジ専用の きん テーマ）。

### 音を かえる・ふやす

- BGM：3声。`BGM_MML[BGM_LEAD]`（リード、@2）/ `BGM_MML[BGM_HARMONY]`（ハーモニー、@1）/ `BGM_MML[BGM_BASS]`（ベース、@0）の 3つが それぞれ **16小節＝8分音符128こ** で おなじ長さ。`pyxel.musics[0].set([BGM_LEAD], [BGM_HARMONY], [BGM_BASS])` で ch0〜2に ながれます（T132 で 29.1秒ループ、Cメジャー）。1小節＝8トークンずつ ならべて かきます。
- 効果音：`SFX_MML` の 辞書。番号は 冒頭の `SND_* = 10..28`。**ぜんぶ ch3（`SFX_CH`）を 共有** します。`SFX_PRIORITY`（1＝ピン・ドロップなど ひんぱんで 弱い音、2＝コイン・UI、3＝ジェム・とる・クリアなど）をもちい、`sfx()` は ch3 が いま ならしている あいだは **おなじ か より弱い 優先度の 音を とばし**、つよい 音だけ わりこませます（ch3 が あいたかは 毎フレーム `_poll_sfx()` が `pyxel.play_pos(3)` で しらべる）。JP用は `SND_JP`（JPかいし）/ `SND_JP_READY`（ゲージ満タン）。
- MML は かならず 実際の Pyxel で パースできるか 確認（`pyxel.sounds[n].mml(text)`）。テンポ `T`、音色 `@0`〜`@3`、音量 `V`、オクターブ `O4`、`>` `＜`、休符 `R`、長さ `8/16/32` など。

### タイトル・チュートリアル・ポーズの 配置

- タイトル：`_draw_title()`。ロゴは 2だん（「ほるほる」y=14、「トレジャー」y=42）。スタートボタンは `TITLE_START_BTN`、あそびかたボタンは `TITLE_HOWTO_BTN`、サウンドは `TITLE_SOUND_BTN`。地面の イラストは `_draw_title()` の なかの 座標リスト。
- チュートリアル：`_draw_tutorial()` と `_draw_tutorial_card()`。カード3まい（`TUTORIAL_CARD_YS = (40, 103, 166)`、高さ 60）。文章は 1行あたり **114px**（かな約11文字）に おさめる。OKボタンは `TUTORIAL_OK_BTN`。カード1は「がめんを タップ！／バケツの いちから／たまが おちて ほるよ！」、カード2の3行目は「メダルに なって つぎへ！」。
- **落下バケツ**：`_move_launcher()` が 毎フレーム `launcher_x` を `LAUNCH_SPEED` で 左右に うごかし、はし（`FIELD_X + LAUNCH_MARGIN` 〜 `FIELD_RIGHT - LAUNCH_MARGIN`）で はんてんします。`_update_play()` の フィールド タップは `drop_ball(None)` を よび、**バケツの いまの いち**から おちます（`drop_ball(x)` に 明示的に x を わたせば その いちから おちる＝テストや ボット用）。描画は `_draw_field()` の「rail strip + big auto-scanning drop bucket」。バケツの 大きさを かえるときは `LAUNCH_MARGIN` と 描画の 巾（34px）を いっしょに 見なおします。
- ポーズ：`_draw_pause()`。パネル (12, 44, 156, 220)、ボタンは `PAUSE_*_BTN`。
- 画面の クリック判定は `_update_title()` / `_update_tutorial()` / `_update_pause()` / `_update_play()`。あたらしいボタンを 足すときは 描画と 判定の 両方に 追加します。

### 保存

- キー：`SAVE_KEY = "horu_horu_treasure_v1"`（ブラウザは `localStorage`、デスクトップは `horu_horu_treasure_save.json`）。
- 項目：`medals / stage / best_stage / jp_gauge / hats / hat / sound_on / tutorial_seen / stats`。
- `stats`: `balls, treasures, collected, lost, clears, bonus, allowances, play_time, jp_clears`（`mini_clears` は ミニゲーム廃止に ともない 削除。古い セーブに あっても 無視します）。
- ラウンドの とちゅう経過（`dig`・`pot`・`balls`）と JPの とちゅうは 保存しません。読み込み時は `gen_stage(stage)` で その ちかいを 最初から つくります。`jp_gauge` は 保存するので、満タンの まま アプリを とじても JPチャレンジは つぎの ラウンドが おわったときに また 発生します（JPの ラウンドが おわったときに 0に もどして 保存）。
- 古い セーブ（`jp_gauge`・`hats`・`hat` が 無い・`mini_clears` が ある）も そのまま 読めます（無い 項目は 0／空、余分な 項目は 無視）。
- 形を かえたら `SAVE_KEY` の 数字を あげるか、`_load_state()` で 移行して ください。

## テスト

```sh
python3 tests/test_sim.py
```

- `tests/fake_pyxel.py` が 描画・サウンド・入力・`Image`・`Font` を 記録する 偽 `pyxel`。
- UI操作は `Game.update(DT, Inp(...))` で 直接テストできます（`Inp(px, py, pressed=True)` で クリック、`Inp(confirm=True)` で Space/Enter、`Inp(cancel=True)` で Esc）。
- `BotBalanceTests` は かんたんなボットに 実際の ラウンドを あそばせます：ボールが おちついて `pot >= 5` なら 「とる！」（まぐまは ゆうよなしなので、ときどき「おしい！」に なる）→ どちらでも つぎの ステージに すすむ／ぜんぶ あつめるまで とらない 欲張りボットは まぐまに おちて「おしい！」→ それでも つぎの ステージに すすむ、を かくにんします（物理や バランスを 変えたときの 回帰テスト）。
- 145件 すべて 通ることを 確認してから コミットしてください。

## Web ビルド

```sh
bash scripts/build_web.sh
```

- `pyxel package` で `main.py` と `assets/`（BDFフォント）を `.pyxapp` に まとめ、`pyxel app2html` で 1枚の HTML に 埋め込みます。
- **ランタイムの自前配信**：`scripts/fetch_runtime.py` が Pyxel 3.0.8 / Pyodide 314.0.8 の 16ファイル（約18MB・sha256 固定）を `runtime/`（gitignore）へ ミラーし、`pyxel.js` の Pyodide URL を `../pyodide/v314.0.8/` に 書きかえます。`build_web.sh` は それを `dist/runtime/pyxel/` に コピーし、書き出し HTML の script タグを `./runtime/pyxel/3.0.8/pyxel.js` に かえています。Pyxel の バージョンを あげる ときは `scripts/fetch_runtime.py` の `FILES` / `BASE` / 書換文字列と この スクリプトの `PYXEL_VERSION`、`pages.yml` の キャッシュキーを いっしょに 更新します（`--force` で 再ダウンロード）。
- 配信は `scripts/serve.py`（`ThreadingHTTPServer`、`.wasm`→`application/wasm`、`/runtime/` と アイコンは `max-age=604800`、`index.html`・`sw.js` は `no-cache`）。systemd ユニットの `ExecStart` も これに さしかえてあります（ユニットファイルは ホームディレクトリの `~/.config/systemd/user/` にあり、リポジトリには 入りません）。
- 読み込み画面には、ランタイムより **さきに** 動く 早期ウォッチドッグ（`window.__hhtBooted` / `__hhtShowError` / 7秒で「すこし じかんが かかります…」/ 45秒で エラー＋再読み込みボタン）を 入れてあります。ランタイムが ハングしても 読み込み中の まま 止まりません。
- そのあと `scripts/build_web.sh` が 次を 追加します：仮想ゲームパッド無効化／全画面ボタン（`lockPortrait()`、`orientation: portrait` マニフェスト）／横向きのときの「たてむきに してね」案内／読み込み画面／`sw.js`（オフラインキャッシュ、BDF と `main.py` の ハッシュで バージョン管理）／`scripts/make_icons.py` による アイコンと manifest.json。
- アイコンの 絵は `scripts/make_icons.py` の `DRAW_ICON()`（32×32 の ピクセル格子）を 編集。
- ビルドしたら、実ブラウザ（Chrome など）で タップ操作・フォント表示・セーブ（`localStorage["horu_horu_treasure_v1"]`）を 確認しましょう。
