#!/usr/bin/env python3
"""Reframe an upright, constant-rate video from timecoded zoom and anchor keys.

Usage: python zoom.py clean.mp4 moves.json reframed.mp4 --width 1080 --height 1920
Each key is [seconds, magnification, anchor_x, anchor_y, easing_to_next_key].
The anchor is a normalized picture point to hold still during a zoom. Set zoom
to 1 for the complete image. Easing can be smooth, out, linear, or hold.
Dependencies: Python with numpy and opencv-python, plus FFmpeg on PATH.
For optional 1080x1920 motion graphics, add --graphics cues.json and install Pillow.
"""
import argparse
import bisect
import json
import math
import subprocess
from pathlib import Path
import cv2
import numpy as np


class Camera:
    def __init__(self, keys):
        self.keys = keys
        self.times = []
        if not keys:
            raise ValueError('Specify at least one camera key.')
        for time, zoom, x, y, curve in keys:
            if not all(math.isfinite(v) for v in (time, zoom, x, y)):
                raise ValueError('Key values must be finite.')
            if time < 0 or (self.times and time <= self.times[-1]):
                raise ValueError('Use strictly increasing timestamps in seconds.')
            if zoom < 1 or not (0 <= x <= 1 and 0 <= y <= 1):
                raise ValueError('Use zoom >= 1 and anchors within [0,1].')
            if curve not in ('smooth','linear','out','hold'):
                raise ValueError('Unknown easing '+str(curve))
            self.times.append(time)

    def at(self, t):
        k = max(0, bisect.bisect_right(self.times, t)-1)
        a = self.keys[k]
        if k == len(self.keys)-1 or a[4]=='hold':
            return tuple(a[1:4])
        b = self.keys[k+1]
        u = max(0,(t-a[0])/(b[0]-a[0]))
        if a[4]=='smooth':
            u = u*u*(3-2*u)
        elif a[4]=='out':
            u = 1-(1-u)**3
        return tuple(a[i]+(b[i]-a[i])*u for i in range(1,4))

    def frame(self, img, t, width, height):
        h,w = img.shape[:2]
        if abs((w/h)/(width/height)-1) > .005:
            raise ValueError('Prepare the same aspect ratio before animating.')
        z,x,y = self.at(t)
        # Fractional translation avoids the two-pixel stutter of integer crops.
        matrix=np.array([[width*z/w,0,-x*width*(z-1)],
                         [0,height*z/h,-y*height*(z-1)]],dtype=np.float64)
        return cv2.warpAffine(img,matrix,(width,height),flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REPLICATE)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source')
    p.add_argument('moves',type=Path)
    p.add_argument('output')
    p.add_argument('--width',type=int,default=1080)
    p.add_argument('--height',type=int,default=1920)
    p.add_argument('--graphics',type=Path,help='Optional JSON cues for a 1080x1920 output.')
    args=p.parse_args()
    if min(args.width,args.height) <= 0 or args.width % 2 or args.height % 2:
        p.error('Use positive even output dimensions.')
    if Path(args.output).exists():
        p.error('Output already exists. Choose a fresh file name.')
    graphics=None
    if args.graphics:
        if (args.width,args.height)!=(1080,1920):
            p.error('Graphics require a 1080x1920 output.')
        from graphics import Graphics
        graphics=Graphics(json.loads(args.graphics.read_text(encoding='utf-8')))
    camera=Camera(json.loads(args.moves.read_text()))
    cap=cv2.VideoCapture(args.source)
    fps=cap.get(cv2.CAP_PROP_FPS)
    if not cap.isOpened() or fps <= 0:
        raise ValueError('Video unavailable or invalid frame rate.')
    expected=round(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24',
         '-s',f'{args.width}x{args.height}','-r',str(fps),'-i','pipe:0',
         '-i',args.source,'-map','0:v:0','-map','1:a:0?',
         '-filter_threads','2','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-threads','5','-c:v','libx264',
         '-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','aac',
         '-b:a','192k','-movflags','+faststart',args.output]
    cv2.setNumThreads(2)
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    n=0
    try:
        while True:
            ok,im=cap.read()
            if not ok:
                break
            frame=camera.frame(im,n/fps,args.width,args.height)
            if graphics is not None:
                graphics.apply(frame,n/fps)
            proc.stdin.write(frame)
            n+=1
    finally:
        cap.release()
        proc.stdin.close()
        status=proc.wait()
    if status or not n:
        raise RuntimeError('Encoding did not complete.')
    if expected>0 and abs(n-expected)>1:
        raise RuntimeError(f'Decoded {n} of {expected} expected frames. Inspect source timing.')
    print(f'{n} frames, {n/fps:.3f} seconds')


if __name__=='__main__':
    main()
