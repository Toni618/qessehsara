(function () {
  "use strict";
  var root = document.getElementById("player");
  if (!root) { return; }

  var tone = root.dataset.tone || "calm";
  var SPEECH = {
    calm: { rate: 0.85, pitch: 0.9 }, joyful: { rate: 1.0, pitch: 1.1 },
    epic: { rate: 0.9, pitch: 0.7 }, mysterious: { rate: 0.85, pitch: 0.8 }
  };
  var SONG = {
    calm: { rate: 0.6, pitch: 1.3 }, joyful: { rate: 0.85, pitch: 1.4 },
    epic: { rate: 0.7, pitch: 0.8 }, mysterious: { rate: 0.65, pitch: 1.0 }
  };

  var narr = document.getElementById("narr-audio");
  var btnSpeak = document.getElementById("btn-speak");
  var speakNote = document.getElementById("speak-note");
  var vocal = document.getElementById("song-vocal");
  var music = document.getElementById("song-music");
  var btnSong = document.getElementById("btn-song");
  var hasSpeech = "speechSynthesis" in window;

  function persianVoice() {
    if (!hasSpeech) { return null; }
    var voices = window.speechSynthesis.getVoices();
    for (var i = 0; i < voices.length; i++) {
      if (/^fa/i.test(voices[i].lang) || /persian|farsi|فارسی/i.test(voices[i].name)) { return voices[i]; }
    }
    return null;
  }

  var speaking = false;
  function speakChunks(chunks, opt, onDone) {
    if (!hasSpeech) { if (onDone) { onDone(); } return; }
    window.speechSynthesis.cancel();
    speaking = true;
    var voice = persianVoice();
    var i = 0;
    (function next() {
      if (!speaking || i >= chunks.length) { speaking = false; if (onDone) { onDone(); } return; }
      var u = new SpeechSynthesisUtterance(chunks[i++]);
      u.lang = "fa-IR";
      if (voice) { u.voice = voice; }
      u.rate = opt.rate; u.pitch = opt.pitch;
      u.onend = next;
      u.onerror = function () { speaking = false; if (onDone) { onDone(); } };
      window.speechSynthesis.speak(u);
    })();
  }
  function stopSpeech() {
    speaking = false;
    if (hasSpeech) { window.speechSynthesis.cancel(); }
  }

  function storyChunks() {
    var text = Array.prototype.map.call(document.querySelectorAll("#story-text p"), function (p) { return p.textContent; }).join(" ");
    return text.split(/(?<=[.!؟?])\s+/).filter(function (s) { return s.trim(); });
  }

  // ----- روایت قصه با صدای مرورگر (اگر فایل صوتی سرور نبود)
  if (btnSpeak) {
    if (!hasSpeech) {
      btnSpeak.disabled = true;
      if (speakNote) { speakNote.textContent = "مرورگر شما خواندن متن با صدا را پشتیبانی نمی‌کند."; }
    } else {
      btnSpeak.addEventListener("click", function () {
        if (speaking) { stopSpeech(); btnSpeak.textContent = "▶ خواندن قصه با صدای مرورگر"; return; }
        if (!persianVoice() && speakNote) {
          speakNote.textContent = "صدای فارسی روی این دستگاه پیدا نشد؛ ممکن است کیفیت صدا پایین باشد.";
        }
        if (vocal) { vocal.pause(); }
        stopSong(true);
        btnSpeak.textContent = "⏸ توقف";
        speakChunks(storyChunks(), SPEECH[tone] || SPEECH.calm, function () {
          btnSpeak.textContent = "▶ خواندن قصه با صدای مرورگر";
        });
      });
      window.speechSynthesis.onvoiceschanged = function () {};
    }
  }

  // ----- آواز + موسیقی
  var singing = false;
  function stopSong(silent) {
    singing = false;
    if (music) { music.pause(); }
    if (vocal) { vocal.pause(); }
    if (!vocal) { stopSpeech(); }
    if (btnSong) { btnSong.textContent = "🎵 پخش آواز با موسیقی"; }
  }
  function startSong() {
    if (narr) { narr.pause(); }
    if (btnSpeak) { stopSpeech(); btnSpeak.textContent = "▶ خواندن قصه با صدای مرورگر"; }
    singing = true;
    btnSong.textContent = "⏸ توقف آواز";
    if (music) { music.volume = 0.3; music.currentTime = 0; music.play().catch(function () {}); }
    if (vocal) {
      vocal.currentTime = 0;
      vocal.play().catch(function () { stopSong(); });
    } else {
      var lines = Array.prototype.map.call(document.querySelectorAll("#lyrics li"), function (li) { return li.textContent; });
      speakChunks(lines, SONG[tone] || SONG.calm, function () { stopSong(); });
    }
  }
  if (btnSong) {
    btnSong.addEventListener("click", function () { if (singing) { stopSong(); } else { startSong(); } });
  }
  if (vocal) { vocal.addEventListener("ended", function () { stopSong(); }); }
  if (narr) { narr.addEventListener("play", function () { stopSong(); }); }
  window.addEventListener("pagehide", function () { stopSpeech(); });
})();
