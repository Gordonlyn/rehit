# ReHit · 正手斜线训练
打开 training.html，点击“只增加 2° 方向角”。默认演示从 13° 到 15°，仅表示物理推演。手动选择左右方向会清空当前组。语音依赖浏览器及系统中文语音，未验证球场噪声与延迟。
配合 Gordon 的 v3.3 使用时，在本目录运行 python3 adapter.py 原仓库/frontend/app/index.html（基线 877d6f56），再打开生成的 v33-local.html。选择 Forehand 并打开 Racket collision，选球拍，点击“导出正手出球 JSON”。训练页读取球速、仰角和旋转，重新设定练习方向、横向位置及无风条件。未修改原始 v3.3。
实际记录格式见 record-template.json，模板为未知球，填写本人复核的过网、是否界内和第一落点后再导入。坐标为近端底线中心起算的纵深和向左为正的横向米数。左侧打右区用 [-4,-2.5]。同一场次内 shot_id 不重复。触网填 net_clear 为 false。导入后选基线或复练。未知单列。刷新清空。
音频复核需要 numpy 和 ffmpeg、ffprobe。运行 python3 audio-events.py 授权视频.mp4 > sound.json，再选择同一视频的人体时序与质量记录及 sound.json。需手动标记触球，脚本只报告突发声，未校正声源传播时间。声音与人体报告由用户确认同源。关节为二维投影。提示依据落点，不做身体发力归因。
测试命令为 node test-training.cjs 和 python3 audio-events.py。重建训练页面使用 npm ci 后运行 node build-training.cjs。engine.local.cjs 来自 ReHit 既有飞行核心。单独目录交付，不覆盖现有网页。原型未验证实战指导有效性。
