#!/bin/sh
# Builds the synthetic test media used by qa_reel.py / qa_vclip.py (needs ffmpeg).
cd /tmp
ffmpeg -v error -y -f lavfi -i "testsrc2=size=720x900:rate=30:duration=4" -c:v libx264 -pix_fmt yuv420p clip_portrait.mp4
ffmpeg -v error -y -f lavfi -i "mandelbrot=size=1280x720:rate=30" -t 4 -c:v libx264 -pix_fmt yuv420p clip_land.mp4
# 7.5 s reel: cut @1.5, fade @3.0, white flash @4.5, cut @6.0, 120 BPM kick track
ffmpeg -v error -y \
 -f lavfi -i "testsrc2=size=540x960:rate=30:duration=1.5" -f lavfi -i "mandelbrot=size=540x960:rate=30" \
 -f lavfi -i "smptehdbars=size=540x960:rate=30:duration=1.7" -f lavfi -i "color=white:size=540x960:rate=30:duration=0.1" \
 -f lavfi -i "life=size=540x960:rate=30:mold=10:ratio=0.5:death_color=#203060:life_color=#ff8800" \
 -f lavfi -i "rgbtestsrc=size=540x960:rate=30:duration=1.5" \
 -f lavfi -i "aevalsrc='0.8*sin(2*PI*55*t)*exp(-14*mod(t\,0.5))+0.12*sin(2*PI*3200*t)*exp(-70*mod(t+0.25\,0.5))':s=44100:d=7.5" \
 -filter_complex "[1:v]trim=duration=1.7,setpts=PTS-STARTPTS[b];[b][2:v]xfade=transition=fade:duration=0.4:offset=1.3[bc];[4:v]trim=duration=1.4,setpts=PTS-STARTPTS[d];[0:v][bc][3:v][d][5:v]concat=n=5:v=1:a=0,format=yuv420p[v]" \
 -map "[v]" -map 6:a -c:v libx264 -c:a aac -shortest test_reel.mp4
# 10 s clip that is still except for action between 6 s and 8 s (best-moment test)
ffmpeg -v error -y -f lavfi -i "color=c=#334455:size=480x854:rate=30:duration=6" -f lavfi -i "testsrc2=size=480x854:rate=30:duration=2" -f lavfi -i "color=c=#334455:size=480x854:rate=30:duration=2" -filter_complex "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p[v]" -map "[v]" -c:v libx264 action_at_6s.mp4
