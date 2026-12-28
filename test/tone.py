import winsound, sys, time, wave, struct, math, os, tempfile
dur = float(sys.argv[1]); w = os.path.join(tempfile.gettempdir(), "tone%d.wav" % os.getpid())
with wave.open(w, "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(22050)
    f.writeframes(b"".join(struct.pack("<h", int(300*math.sin(2*math.pi*440*i/22050))) for i in range(22050)))
winsound.PlaySound(w, winsound.SND_FILENAME | winsound.SND_LOOP | winsound.SND_ASYNC)
time.sleep(dur)
