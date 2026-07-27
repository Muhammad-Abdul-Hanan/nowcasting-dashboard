import { formatFrameTime } from "./utils.js";

export function createTimelineController({ onFrameChange, onPlayStateChange }) {
  const els = {
    play: document.getElementById("btn-play"),
    prev: document.getElementById("btn-prev"),
    next: document.getElementById("btn-next"),
    slider: document.getElementById("timeline-slider"),
    track: document.getElementById("timeline-track"),
    timeLabel: document.getElementById("timestamp-label"),
    frameCounter: document.getElementById("frame-counter"),
    speed: document.getElementById("speed-select"),
    loop: document.getElementById("loop-toggle"),
    liveBadge: document.getElementById("live-badge"),
  };

  let frames = [];
  let currentIndex = 0;
  let playing = false;
  let timer = null;

  function getIntervalMs() {
    return Math.round(1000 / parseFloat(els.speed.value));
  }

  function updateTicks() {
    els.track.innerHTML = "";
    if (frames.length <= 1) return;

    frames.forEach((_, i) => {
      const tick = document.createElement("span");
      tick.className = "timeline-tick" + (i === currentIndex ? " active" : "");
      tick.style.left = `${(i / (frames.length - 1)) * 100}%`;
      tick.title = formatFrameTime(frames[i].time || frames[i].id);
      tick.addEventListener("click", () => {
        stop();
        goTo(i);
      });
      els.track.appendChild(tick);
    });
  }

  function updateLabels() {
    if (!frames.length) {
      els.timeLabel.textContent = "No frames available";
      els.frameCounter.textContent = "";
      return;
    }

    const frame = frames[currentIndex];
    els.timeLabel.textContent = formatFrameTime(frame.time || frame.id);
    els.frameCounter.textContent = `${currentIndex + 1} / ${frames.length}`;
    els.slider.value = currentIndex;
    els.liveBadge.classList.toggle("hidden", currentIndex !== frames.length - 1);
    updateTicks();
  }

  function goTo(index) {
    if (index < 0 || index >= frames.length) return;
    currentIndex = index;
    updateLabels();
    onFrameChange(index);
  }

  function start() {
    if (!frames.length) return;
    playing = true;
    els.play.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>`;
    els.play.classList.add("playing");
    timer = setInterval(() => {
      let next = currentIndex + 1;
      if (next >= frames.length) {
        if (els.loop.checked) next = 0;
        else {
          stop();
          return;
        }
      }
      goTo(next);
    }, getIntervalMs());
    onPlayStateChange(true);
  }

  function stop() {
    playing = false;
    els.play.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><polygon points="8,5 19,12 8,19"/></svg>`;
    els.play.classList.remove("playing");
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
    onPlayStateChange(false);
  }

  function togglePlay() {
    playing ? stop() : start();
  }

  function setFrames(newFrames) {
    frames = newFrames;
    currentIndex = 0;
    els.slider.max = Math.max(0, frames.length - 1);
    els.slider.value = 0;
    updateLabels();
  }

  els.play.addEventListener("click", togglePlay);
  els.prev.addEventListener("click", () => {
    stop();
    goTo(currentIndex - 1);
  });
  els.next.addEventListener("click", () => {
    stop();
    goTo(currentIndex + 1);
  });
  els.slider.addEventListener("input", (e) => {
    stop();
    goTo(parseInt(e.target.value, 10));
  });
  els.speed.addEventListener("change", () => {
    if (playing) {
      stop();
      start();
    }
  });

  return { setFrames, goTo, stop, getCurrentIndex: () => currentIndex };
}
