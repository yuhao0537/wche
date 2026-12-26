# Virtual-Video · 骨骼虚拟视频工程

CPU / Blender 3.6 本地化的「骷髅虚拟演员 + 自动短剧」流水线。
纯骨骼本色出演（不做蒙皮），可戴墨镜、瓜皮帽、草帽等配饰。

## 成片
- `有求必应_公园算命摊.mp4` — 骨半仙大树下支摊「有求必应」，坐圆凳摇签解惑（76s）
- `报菜名_赛博相声园子.mp4` — 双骨赛博相声贯口（53.6s）
- `深夜加班的两具骷髅.mp4` — 双骨短剧（30s）
- `action_library_demo.mp4` — 28 段纯数学动作总览（43s）
- `ik_walk_world.mp4` — IK 锁脚步态走路

## 目录
| 目录 | 内容 |
| --- | --- |
| 根目录 `*.py` | 骨架构建、RPM 动捕重定向、IK 走路、28 clip 动作库、中文指令路由、探针与快拍工具 |
| `fortune/` | 《有求必应》公园算命摊全流水线（剧本/TTS/导演/混音/口型/Blender 场景/说明） |
| `skit/`, `skit2/` | 两部双角色短剧全流水线（剧本/TTS/分镜/字幕/口型/Blender 场景/说明） |
| `flesh/` | 早期 2.5D 贴片蒙皮实验（主人已弃用，仅留档） |
| `archive/` | 走路 v1 存档脚本 |

## 核心资产与算法
- **骨架**：Rigify 225 骨（35 DEF + IK/FK 控制 + 3 表情骨）+ 154 块骨头部件；`.blend` 大工程不在仓库内，可用 `build_rigify_skeleton.py` 等脚本重建。
- **动捕重定向**：`retarget_rpm.py` 把 Ready Player Me GLB 重定向到 Rigify FK 控制骨（世界空间增量桥接公式）。
- **IK 锁脚步态**：`build_ik_walk.py` 直接驱动 `foot_ik.L/R`，支撑相世界锁死、摆动相 smoothstep + 抬脚，膝盖极向量 `thigh_ik.L +90° / .R -90°`。
- **纯数学动作库**：`clip_library.py`（28 clip）+ `action_router.py`（中文关键词全局长度降序匹配 + posture 状态机过渡）。
- **口型/眨眼**：`CTRL_Mouth` 沿局部 -Y 下拉下颌，`CTRL_Blink.L/R` 压扁眼窝灵魂火；由 mp3 逐帧 RMS 驱动。

详见各子目录 `README.md` 与项目记忆。
