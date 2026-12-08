# Final loudness pass on the whole reel (incl. CTA card): two-pass linear loudnorm -> -14 LUFS, TP -1.5 dBTP; video copied.
import json, subprocess, sys
src, dst = sys.argv[1:3]; I, TP = -14.0, -1.5
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", src, "-af", f"loudnorm=I={I}:TP={TP}:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(r[r.rindex("{"):r.rindex("}") + 1]); print("measured", m["input_i"], "LUFS", m["input_tp"], "dBTP")
af = (f"loudnorm=I={I}:TP={TP}:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
      f"measured_thresh={m['input_thresh']}:offset={m['target_offset']},aresample=48000")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-nostdin", "-i", src, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af", af,
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", dst], check=True)
