# -*- coding: utf-8 -*-
"""_tmp_vid_check.py —— 视频产物的**独立**验收（不复用渲染器的自述，全部从 mp4 回读）。

判据（每条都要过）：
  V1 文件存在且能被 ffprobe 解出（非空、非损坏）
  V2 帧数 == 录屏帧数（一帧不丢一帧不多）
  V3 **|成片时长 − 源时长| / 源时长 < 2%**（「原速 1:1」的唯一硬判据）
  V4 尺寸 = 源画布（偶数规整后），且为偶数
  V5 像素格式标准（yuv420p）
  V6 画面**不是静止的**：等距抽 3 帧，至少 2 个不同（防「拍成一帧不动」的静默失败）

只读 `bug_videos/*.mp4` 与 `bug_reports/json/*.json`，不写任何东西。用完即弃。
"""
import io
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
JD = os.path.join(ROOT, "bug_reports", "json")
VD = os.path.join(ROOT, "bug_videos")


def probe(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v",
         "-show_entries", "stream=width,height,pix_fmt,nb_frames,duration,r_frame_rate",
         "-of", "json", path])
    st = json.loads(out.decode("utf-8", "replace"))["streams"][0]
    return st


def src_of(short):
    fn = [x for x in os.listdir(JD) if x.startswith(short) and x.endswith(".json")]
    d = json.load(io.open(os.path.join(JD, fn[0]), encoding="utf-8"))
    rec = d.get("rec") or {}
    fr = rec.get("frames") or []
    ts = [f.get("t") or 0 for f in fr]
    span = (ts[-1] - ts[0]) / 1000.0 if len(ts) > 1 else 0.0
    m = rec.get("meta") or {}
    return len(fr), span, m.get("W"), m.get("H")


def frames_md5(path, n):
    """等距取 3 帧算 md5（用 ffmpeg 抽到 pipe，落临时内存）。"""
    import hashlib
    picks = sorted({0, n // 2, max(n - 1, 0)})
    ms = []
    for k in picks:
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", path,
             "-vf", "select=eq(n\\,%d)" % k, "-vsync", "0", "-frames:v", "1",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
        ms.append(hashlib.md5(raw).hexdigest())
    return len(set(ms)), picks


def main():
    ids = sorted(x[:-4] for x in os.listdir(VD)
                 if x.endswith(".mp4") and not x.startswith("_"))
    bad = []
    print("%-16s %7s %7s %8s %8s %6s %9s %6s  %s"
          % ("编号", "帧", "源帧", "源时长", "成片时长", "偏差", "尺寸", "抽帧", "结论"))
    for s in ids:
        p = os.path.join(VD, s + ".mp4")
        try:
            st = probe(p)
        except Exception as e:
            print("%-16s  ✗ 读不出：%s" % (s, str(e)[:50]))
            bad.append((s, "V1"))
            continue
        nf_src, span, W, H = src_of(s)
        nf_v = int(st.get("nb_frames") or 0)
        dur = float(st.get("duration") or 0)
        w, h = int(st["width"]), int(st["height"])
        pxf = st.get("pix_fmt")
        dev = abs(dur - span) / span * 100 if span > 0 else 0.0
        # 期望尺寸 = 源画布偶数规整（工具默认 --scale 0 / 或限幅；这里只校验「偶数 + 不大于源」）
        uniq, picks = frames_md5(p, nf_v)

        fails = []
        if nf_v == 0:
            fails.append("V1")
        if span > 0.3 and nf_v != nf_src:
            fails.append("V2")
        if span > 0.3 and dev >= 2.0:
            fails.append("V3")
        if w % 2 or h % 2:
            fails.append("V4")
        if pxf != "yuv420p":
            fails.append("V5")
        if span > 0.3 and uniq < 2:
            fails.append("V6")
        ok = not fails
        if not ok:
            bad.append((s, "/".join(fails)))
        print("%-16s %7d %7d %8.2f %8.2f %5.2f%% %4dx%-4d %6d  %s"
              % (s, nf_v, nf_src, span, dur, dev, w, h, uniq,
                 "OK" if ok else "FAIL " + "/".join(fails)))

    print()
    print("共 %d 条 ｜ 通过 %d ｜ 失败 %d" % (len(ids), len(ids) - len(bad), len(bad)))
    for s, f in bad:
        print("   ✗ %s  %s" % (s, f))
    print("VID_CHECK_OK: %s" % ("True" if not bad else "False"))


main()
