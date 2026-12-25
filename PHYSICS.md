# Blood で書いた物理エンジン

2D 剛体、3D 剛体、Noita 風の落下粒子、壊れる 3D ボクセルの 4 種類。Blood の標準ライブラリだけで動く。

```sh
just physics-demo sand > sand.png      # 砂・水・油・溶岩・火薬と爆発
just physics-demo rigid2 > rigid2.png  # ピラミッドに球を打ち込む
just physics-demo voxel > voxel.png    # ビルを鉄球で撃ち、根元を爆破して倒す
just physics-test                      # 4 種類のテスト
just physics-bench                     # Blood 版だけを計測
```

既存エンジンとの比較結果と測り方は [bench/PHYSICS.md](bench/PHYSICS.md) にまとめた。

## 落下粒子

![砂、水、溶岩、爆発](physics/images/sand.png)

[`playground.sand`](physics/sand.blood) は 1 セルを 1 バイトで持つ。下位 4 ビットが物質、上位 4 ビットが寿命か色むらを表す。物質は空気、火、蒸気、煙、油、水、酸、溶岩、砂、燃えさし、火薬、木、石、金属など 16 種類。

```blood
provide { std.tasks.PoolTasks } {
    let w = playground.sand.World.new(640, 360, 1)  // 幅, 高さ, 乱数の種
    w.fill_rect(0, 340, 640, 360, playground.sand.STONE)
    w.fill_circle(320, 80, 40, playground.sand.SAND)
    w.explode(320, 300, 30, 4.0)
    w.step()
    let cell = w.get(320, 200)
}
```

- 移動は「重さの違う 2 セルの交換」だけで表す。反応と爆発を除いて粒子は増えも減りもしない。
- 32 × 32 セルのチャンクごとに、前の tick で変化した場所とその周囲だけを処理する。すべて止まれば費用はほぼ 0 になる。
- 1 行 32 セルを SIMD で同時に動かす。まず全体を落とし、次に塞がった粒子だけを斜めと横へ動かす。
- 動いているチャンクが 256 個以上あり、`BLOOD_THREADS` が 2 以上なら、64 行ずつの帯に分けて並列に進める。スレッド数を変えても結果は同じ。

## 2D 剛体

![ピラミッドに球を打ち込む](physics/images/rigid2.png)

[`World2`](physics/rigid2d.blood) の形は「角を丸めた箱」1 種類で、箱・円・カプセルを表す。

```blood
let w = playground.rigid.World2.new(0.0, -10.0)
let _ = w.add(playground.rigid.Body2.fixed(0.0, -1.0, 50.0, 1.0))
let box = w.add(playground.rigid.Body2.box(0.0, 5.0, 0.5, 0.5))
let ball = w.add(playground.rigid.Body2 { restitution: 0.5, ..playground.rigid.Body2.circle(2.0, 5.0, 0.4) })
w.pin(box, ball, 1.0, 5.0)  // 2 つの物体を 1 点でつなぐ
w.step(1.0 / 60.0)
let (x, y) = w.position(box)
```

## 3D 剛体

[`World3`](physics/rigid3d.blood) は箱と球を扱う。使い方は 2D と同じで、`Body3.box`、`Body3.ball`、`Body3.fixed` を `add` する。`remove` した番号は再利用する。

2D と 3D は同じ組み立て方をしている。

- 接触を「同じ物体が 2 度出てこない」色に分け、8 組ずつ束ねる。衝突判定から反復計算、位置の更新まで、AVX2 の 8 レーンをそのまま使う。
- 1 step を 4 つに刻み、[Box2D v3 の Soft Step](https://box2d.org/posts/2024/02/solver2d/) と同じ考え方で「弱いばねで解く → 進める → ばねなしで解き直す」を繰り返す。
- 余白つき AABB が重なっただけの組は待ち行列に置き、触れてから色に入れる。
- 相対的にほとんど動いていない接触面は、作り直さずに使い回す ([Box2D / Box3D の Contact Recycling](https://box2d.org/posts/2026/10/contact-recycling/) と同じ考え方)。
- 前の step の力積は、接触ごとに加え直さず、物体ごとの合計として次の step の初速に足す。接触面を作り直したときは差だけを足す。
- 3D の接触面は 4 点を 2 点ずつ同時に解く。球は接触点が 1 つなので、専用の短い式で解く。
- 物体の並びと 8 レーンの並びとの変換は、バイト列の並べ替え (`u8x32.swizzle`) で書く。`f32x8.from_array` で書くと要素ごとに分解され、命令数が約 3 倍になる。

### 休止

止まった物体は 1 個ずつ休ませ、休んだものどうしの接触は解かない。既存のエンジンの多くは、つながった物体の塊 (アイランド) がすべて止まるまで休ませない。

- 休んでいる物体も、動いている隣から受ける力積の合計は計算し続ける。合計が休み始めたときから 1 割ほど変わるか、強くぶつかられると起きる。支えが抜けたときも、荷重を静かに載せたときも、この仕組みで動き出す。
- `w.resting()` で休んでいる数が分かる。`w.rest = false` にすると誰も休ませない。

### 複数スレッド

[`Bands2`](physics/bands2d.blood) と [`Bands3`](physics/bands3d.blood) は、`World2` / `World3` と同じ使い方のまま、`step` を複数のスレッドで進める。

```blood
provide { std.tasks.PoolTasks } {
    let w = playground.rigid.Bands3.new(0.0, -10.0, 0.0)  // Bands3.of(world) で、今ある世界も引き継げる
    let _ = w.add(playground.rigid.Body3.fixed(0.0, -1.0, 0.0, 100.0, 1.0, 100.0))
    for i in 0..5000u64 { let _ = w.add(playground.rigid.Body3.box((i % 50).to_f32(), (i / 50).to_f32() + 0.5, 0.0, 0.5, 0.5, 0.5)) }
    w.step(1.0 / 60.0)
    let world = playground.rigid.Bands3.into_world(move w)  // 1 つの世界に戻す
}
```

- 動く物体が 800 個以上あれば、物体が長く広がっている軸に沿って最大 8 個の帯に切り、帯ごとに `World2` / `World3` を 1 つ持つ。800 個未満なら分けずに、1 スレッドで進める。
- 隣り合う帯の間の接触は「継ぎ目」が、両側の物体の写しを使って解く。待ち合わせるのは隣どうしだけで、全員がそろうのを待つのは、離れた帯どうしが触れている間に限る。
- スレッド数は環境変数 `BLOOD_THREADS` か `w.threads` で決める。変えても結果は 1 ビットも変わらない。ただし接触を解く順が違うので、`World2` / `World3` の結果とは少しずれる。
- 分けて持つ手間があるので、1 スレッドで動かすなら `World2` / `World3` のほうが速い。
- 空いているコアより多いスレッドを使うと、待ち合わせが長引いて 1 スレッドより遅くなることがある。描画などほかの処理が同時に走るなら、その分 `threads` を減らす。

## 壊れるボクセル

![ビルを鉄球で撃ち、根元を爆破する](physics/images/voxel.png)

[`VoxelWorld`](physics/voxel.blood) は `World3` の上で動き、箱や球とも一緒に使える。強くぶつかった場所を砕き、つながりが切れた部分は別の物体として動き出す。

```blood
let w = playground.rigid.VoxelWorld.new(0.1, 0.0, -10.0, 0.0)  // 1 ボクセルの大きさ (m), 重力
let _ = w.add_body(playground.rigid.Body3.fixed(0.0, -1.0, 0.0, 50.0, 1.0, 50.0))
let wall = playground.rigid.Model.block(40, 30, 4)
wall.fill((15, 10, 0), (25, 20, 4), false)  // 窓を開ける
let id = w.add(wall, playground.rigid.Voxels { x: 0.0, y: 1.5, z: 0.0, rooted: true, strength: 12.0 })
let _ = w.add_body(playground.rigid.Body3 { vz: 30.0, density: 8.0, ..playground.rigid.Body3.ball(0.0, 0.6, -5.0, 0.4) })
w.explode(1.5, 1.0, 0.0, 0.5, 6.0)  // 位置, 半径, 破片を飛ばす速さ
w.step(1.0 / 60.0)
```

- 砕ける量は、衝突で失われるエネルギーと材料の強さ `strength` (m/s) で決まる。支えきれない重みが 2 step 続けてかかった場所も潰れる。
- 形は 1 行を 64 ビット整数 1 個で持つ。連結判定も質量と慣性の計算も、行ごとのビット演算で進める。
- 衝突判定は、縁にあるボクセルに 0.25 ボクセルの小さな球を置き、相手の格子に当てる。相対的に動ける距離から「次に調べ直すまでの余裕」を求め、触れえない組は飛ばす。
- 描画には `model(i)` と `lattice(i)` を使う。形と、格子の原点・3 軸の世界座標が取れる。
- `step` の代わりに `step_parallel` を呼ぶと、複数のスレッドで進む。`provide { std.tasks.PoolTasks }` の中で呼ぶ。結果は `step` と 1 ビットも違わないので、途中で切り替えてもよい。
- `step_parallel` が分け合うのは、衝突判定、壊れる場所を探す仕事、接触を解く計算。解く計算は、接触面が 1,200 枚以上あれば、物体を最大 4 つの帯に分けて手分けする。それより少なければ 1 スレッドで解く。仕事が少ない step では、自動で使うスレッドを減らす。上限は環境変数 `BLOOD_THREADS` か `w.threads` で決める。

## 制限

- 1 物体の幅 (x 方向) は 62 ボクセルまで。高さと奥行きに上限はない。
- 固定した建物は、つながっている限り倒れない。重みでたわんで折れる計算はしていない。
- 剛体の形は箱・円・カプセル (2D) と箱・球 (3D) だけで、凸多角形やメッシュは扱わない。3D には関節がない。
- ボクセルの爆破や切り離しは 1 スレッドで動く。`Bands2.pin` は帯に分けた世界をいったん 1 つに戻すので、毎 step 呼ぶと遅い。関節でつないだ物体と、`VoxelWorld` の中の物体は休ませない。
- 落下粒子に速度はなく、1 tick に 1 セルずつ落ちる (塊が帯の境目を越えるときは 2 セル落ちることがある)。
- 速さは x86-64 の AVX2 で確かめた。ほかの CPU では測っていない。
