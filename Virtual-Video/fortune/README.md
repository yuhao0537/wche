# 《有求必应》· 公园大树下算命摊（小骨头第三部短片）

纯骨头、零蒙皮。小骨头戴墨镜（金边蛤蟆镜）+ 瓜皮帽当「骨半仙」，坐在大树旁算命摊的圆凳上给人解惑；来求卦的顾客是戴草帽、眼窝青色灵魂火的小骨头。

## 成片

- `D:\虚拟视频\有求必应_公园算命摊.mp4`（约 76.1s / 720×406@24fps / H.264 + AAC，含配音、公园环境音、音效、ASS 字幕）
- 工程：`fortune/fortune_park.blend`

## 元素对照需求

- **蒙皮不要**：直接沿用 `walk_world.blend` 的 154 块骨骼网格小骨头，无皮肤贴片。
- **戴墨镜**：金边蛤蟆镜（双梁 + 黑亮镜片 + 金镜腿）刚性挂在 `DEF-spine.006`（Cranium 蒙皮骨），外加瓜皮帽；顾客戴宽檐草帽区分角色。
- **大树边、公园**：左侧大树（板根 + 8 大枝 + 多层树冠）、草地 + 草簇 + 落叶、弧形石板步道与右侧石径、背景树群、灌木、白木栅栏、公园长椅（右侧后景）、复古路灯、小野花。
- **算命摊位**：
  - 四杆米白布棚 + 红金前帷幔、两盏微风轻晃的红灯笼；
  - 黑漆金字匾 **「有求必应」**（楷体 `simkai.ttf` 立体金字，挂在大师头顶上方）；
  - 右侧竖幡 **「铁口直断」**（白布红框红字，微风摆动）；
  - **小桌**：桌面八卦黄垫 + 八卦爻纹 + 方外圆内罗盘、水晶球、三枚方孔铜钱、黄纸符与朱文、毛笔；短桌围 **「未卜先知」**（露出桌下凳腿与腿脚）；
  - **签筒**：17 根普通竹签 + 1 根红头「上上签」；摇签时签筒跟右手零滑移（二次烘焙 `hand_to_tube_local` 矩阵），摇完红头签跳出并一直露在筒口。
- **坐凳子、在小桌后解惑**：圆木凳 + 红坐垫，坐垫顶面精确 `z=0.310m`（实测骨盆 Sacrum 最低点在 `hips` 下移 `-0.088m` 时正好 `z=0.312m`，贴合不悬空）；手搭桌面 IK 缩放恒为 `1.000`（臂长 0.326m 限制内）；L04 侧面镜头完整展示坐凳子全身轮廓。

## 流水线（在 `D:\虚拟视频\fortune` 下复跑）

| 文件 | 作用 |
|---|---|
| `fortune_script.json` | 角色（音色/语速/音高）与 14 句剧本 |
| `fortune_make_tts.py` | edge-tts 并发 3 + 重试合成 `audio/L*.mp3` → `audio/lines_tts.json` |
| `fortune_pose.py` | 坐姿基准 `seat_static()` 与 10 个坐姿动作（推墨镜/打量/掐指/摇签/甩锅/指路/摊手/点头/摇头/指招牌），首尾精确回坐姿 |
| `fortune_director.py` | 排期台词、A 坐姿动作、B 站姿动作（`clip_library`）、16 个镜头预设、音效点 → `timeline.json`（自动校验重叠与衔接） |
| `fortune_make_media.py` | numpy 混音：人声 + 风声树叶沙沙 + 鸟鸣 + 摇签竹筒哗啦声 + 出签声 + 木鱼 + 开场/片尾铜磬 → `audio/mix.wav`；生成 `subs.ass` |
| `fortune_make_lipsync.py` | 逐句 mp3 RMS 包络 → `lipsync.json`（`CTRL_Mouth` 下颌平移 + `CTRL_Blink` 眨眼） |
| `fortune_build_blender.py` | 清场（去 `RigRoot` 的 Follow Path 约束与赛博网格）→ 建公园摊位 → 复制角色挂配饰 → 逐帧烘焙动作/口型/镜头/幡灯摆动/签筒道具 → 保存 `.blend` 并渲染 |

### 复跑命令

```bash
python fortune_make_tts.py
python fortune_director.py
python fortune_make_media.py
python fortune_make_lipsync.py
# 快拍验证（17 张到 snap/）
SKIP_RENDER=1 "D:/虚拟视频/Blender/blender.exe" --background --python fortune_build_blender.py
# 正式渲染（frames/f_%04d.png）
"D:/虚拟视频/Blender/blender.exe" --background --python fortune_build_blender.py
# 合成烧字幕
ffmpeg -y -framerate 24 -i frames/f_%04d.png -i audio/mix.wav \
  -vf "ass=subs.ass,fade=t=in:st=0:d=0.4,fade=t=out:st=75.2:d=0.85" \
  -af "afade=t=in:st=0:d=0.25,afade=t=out:st=75.2:d=0.85" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 -preset medium -c:a aac -b:a 160k -shortest \
  "D:/虚拟视频/有求必应_公园算命摊.mp4"
```

## 关键坑记录

- `walk_world.blend` 的 `RigRoot` 自带 `Follow Path` 约束，只清 `animation_data` 没用，必须 `constraints.remove(c)`，否则骨架被路径拽走、所有局部坐标失真。
- 不要用 `parent_keep` 在未 `view_layer.update()` 前读 `parent.matrix_world`（懒更新矩阵为旧值，子物体会翻倍偏移）。静态物件直接改 `matrix_world`；摆动件存 `M_rest` 后每帧写 `M_anim @ M_rest` 分解出的 `location/rotation_euler`。
- `o.data.vertices` 是未蒙皮顶点，量骨盆/头骨高度必须用骨骼 `pose.bones` 或 `evaluated_get` 后的顶点。
- 骨骼配饰（墨镜/帽子）在 root 位于原点、骨架 rest 时建模，记录 `M_want = ob.matrix_world.copy()`，设 `parent_type='BONE'` 后恢复 `ob.matrix_world = M_want` 即可刚性跟随。
- `thigh_ik.L` 局部 Y 轴 `+90°`、`.R` `-90°` 膝盖朝正前方（`-Y`）；坐姿脚踝局部 `y=-0.19, z=0.10` 时小腿自然向下、不罗圈腿。
