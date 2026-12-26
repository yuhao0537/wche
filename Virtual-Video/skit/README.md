# 深夜加班的两具骷髅（AI 剧组流水线 Demo）

30 秒双角色短剧：编剧 → 导演分镜 → 程序化场景 → 多角色装配 → 双音色配音 → 中文字幕 → Blender 渲染 → ffmpeg 合成。
全流程零付费、纯 CPU（除 edge-tts 联网配音外全部本地）。

## 目录

| 文件 | 作用 |
|---|---|
| `skit_script.json` | ① 剧本：标题、角色表（音色/语速）、逐句台词 |
| `skit_make_tts.py` | ② 配音：edge-tts 逐句合成 `audio/L*.mp3` + 实测时长 `audio/lines_tts.json` |
| `skit_director.py` | ③ 导演：台词排期 + 动作表 + 9 个机位分镜 + 字幕卡 → `timeline.json`（含动作重叠/衔接校验） |
| `skit_make_media.py` | ④ 音字：整轨混音 `audio/mix.wav`（48k 单声道）+ `subs.ass`（角色名配色/片头/片尾） |
| `skit_make_lipsync.py` | ⑤ 口型/眨眼：逐句 mp3 按 24fps 帧窗算 RMS → `jaw[720]`（快开慢收、有声音至少微张、峰值归一化）+ `blink[720]`（每 2.2~4s 眨一次，4 帧闭眼）→ `lipsync.json` |
| `skit_build_blender.py` | ⑥ 场景+表演+渲染：程序化赛博办公室、复制双角色、逐帧姿态/口型/眨眼与运镜 → `night_office.blend` + `frames/f_*.png` |
| `lipsync.json` | 逐帧口型与眨眼曲线（0..1） |
| `timeline.json` | 唯一真相源：台词起止、两角色 clip 排期、机位表、字幕卡 |
| `night_office.blend` | 可交互动画的 Blender 工程（两角色 + 道具 + 36 个着色/灯光） |
| `subs.ass` / `audio/mix.wav` | 外挂字幕与完整配音轨 |
| `snap/` | 快照验证图（含 ASS 烧录测试） |

## 复跑命令（在 `D:\虚拟视频\skit` 下）

```bash
python skit_make_tts.py          # 改了台词才需要重跑（联外网）
python skit_director.py          # 改动作/分镜/台词停顿后重跑
python skit_make_media.py        # 重出混音与字幕
python skit_make_lipsync.py      # 改了台词/时间轴后重出逐帧口型+眨眼

# 快拍验证（十几秒），不整段渲染
SKIP_RENDER=1 "D:/虚拟视频/Blender/blender.exe" --background --python skit_build_blender.py

# 正式渲染 720 帧（24fps × 30s），约 5 分钟
"D:/虚拟视频/Blender/blender.exe" --background --python skit_build_blender.py

# 合成成片：烧字幕 + 混音轨 + 头尾淡入淡出
ffmpeg -y -framerate 24 -i frames/f_%04d.png -i audio/mix.wav \
  -vf "ass=subs.ass,fade=t=in:st=0:d=0.35,fade=t=out:st=29.15:d=0.85" \
  -af "afade=t=in:st=0:d=0.2,afade=t=out:st=29.15:d=0.85" \
  -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 160k -shortest \
  "D:/虚拟视频/深夜加班的两具骷髅.mp4"
```

## 角色与分镜

- **老骨（A，左）**：`zh-CN-YunxiNeural`（-6Hz），青色领带；动作：伸懒腰、思考、摇头、俯卧撑×2、跳起欢呼、挥手
- **小骨（B，右）**：`zh-CN-XiaoyiNeural`（+10Hz），粉色蝴蝶结；动作：点头、摊手、鼓掌、欢呼、跳、双手挥
- 9 个镜头：开场推近 → 双人中景 → 小骨近景 → 老骨近景 → 双人中景 → 俯卧撑低机位 → 小骨近景 → 欢呼双人 → 拉远收尾
- 字幕色彩：老骨 `#00E5FF`、小骨 `#FF6BD6`、正文白色、微软雅黑 21px

## 口型与眨眼（音频驱动）

- 骨架自带 `CTRL_Mouth`（权重 100% 带 Chin / JawBody / JawRamus / LowerTooth_0..5，共 11 块；父骨 `DEF-spine.006`）与 `CTRL_Blink.L/R`（带 `SoulGlow.L/R`）。
- 实测：`CTRL_Mouth.location = (0, -d, 0)` 沿骨骼局部 -Y（=头骨向下）整体下拉下颌，d=0.062*jaw（最大 6.2cm）；旋转 CTRL_Mouth 绕 X 几乎只前后摆下巴、不开合，所以用平移。
- `CTRL_Blink` scale.y 压扁：`sy = max(0.07, 1 - 0.93*blink)`，eyes 变细缝 = 闭眼。
- 口型算法：每句 mp3 解码 48k 单声道 → 每个视频帧（1/24s 窗）算 RMS（与台词起始时间对齐）→ 阈值/峰值归一化（92 分位峰）→ 快开慢收（`hold=max(target, hold*0.48)`）→ 微平滑 → `jaw 0..1`；有能量保证 ≥0.22 微张，避免只动一帧。
- 当前局限：口型是**音量包络**驱动（张合幅度跟响度，不分音素），不是音素级 viseme；表情只做了眨眼，没有眉/眼珠/情绪表情。

## 已知边界

- 口型/眨眼已接；尚未做眉/眼珠表情、肢体接触与道具交互
- 渲染 720×406@24fps，EEVEE 10 采样，约 2.5~3 帧/秒
- 改一句台词：改 `skit_script.json` → 重跑 tts → director → media → lipsync → 重渲（或只重渲受影响部分）
