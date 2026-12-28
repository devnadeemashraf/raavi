const $ = (query, root = document) => root.querySelector(query);
const $$ = (query, root = document) => [...root.querySelectorAll(query)];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const make = (tag, className, text) => Object.assign(document.createElement(tag), { className, textContent: text ?? '' });
const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

/** Only one sound plays at a time. */
let stopCurrent = () => {};
function takeOver(stop) {
  stopCurrent();
  stopCurrent = stop;
}
function setButton(button, playing, idle) {
  $('use', button).setAttribute('href', playing ? '#pause' : '#play');
  const label = $('span', button);
  if (idle) label.textContent = playing ? 'Pause' : idle;
}

/* Hero: every word has a spelled-out and a joined form. The pen decides which one shows. */

const lines = $$('.line');
const REST = 7;
const pen = $('#pen');
const hear = $('#hear');
let voice;
let intro = true;

// The same scatter on every visit.
let seed = 7;
const random = (spread) => {
  seed = (seed * 16807) % 2147483647;
  return ((seed / 2147483647) * 2 - 1) * spread;
};
function scatter(element, x, y, turn) {
  element.style.setProperty('--x', `${random(x).toFixed(3)}em`);
  element.style.setProperty('--y', `${random(y).toFixed(3)}em`);
  element.style.setProperty('--r', `${random(turn).toFixed(0)}deg`);
  return element;
}

for (const line of lines) {
  for (const word of [...line.children]) {
    const whole = make('span', 'whole', word.textContent);
    const broken = make('span', 'broken');
    const letters = make('span');
    broken.append(letters);
    broken.ariaHidden = 'true';
    for (const letter of word.textContent.replace(/[،۔,।]/g, '')) {
      letters.append(scatter(make('b', '', letter), 0.03, 0.2, word.lang === 'en' ? 20 : 11));
    }
    word.replaceChildren(whole, broken);
  }
}

function drawPen(value) {
  pen.value = value;
  pen.ariaValueText = `${Math.floor(value)} of 12 words mended`;
  $$('.beads span').forEach((group, index) => {
    [...group.children].forEach((bead, place) => bead.classList.toggle('hit', value - index > (place + 0.5) / group.children.length));
  });
  for (const line of lines) {
    [...line.children].forEach((word, index) => {
      const share = clamp(value - index, 0, 1);
      word.style.setProperty('--f', share);
      word.classList.toggle('ok', share > 0.5);
      word.classList.toggle('now', Boolean(voice && !voice.paused) && share > 0 && share < 1);
    });
  }
}

/** Loose letters are wider than the joined word, so shrink them until they fit its place. */
function fitLetters() {
  const pencil = document.createElement('canvas').getContext('2d');
  for (const word of $$('.line:not([hidden]) > span')) {
    const letters = $('.broken > span', word);
    const { fontFamily, fontWeight } = getComputedStyle(letters);
    pencil.font = `${fontWeight} 100px ${fontFamily}`;
    for (const letter of letters.children) {
      // Nastaliq ink reaches past the space a letter claims, so claim that too.
      const ink = pencil.measureText(letter.textContent);
      letter.style.marginLeft = `${Math.max(0, ink.actualBoundingBoxLeft) / 100}em`;
      letter.style.marginRight = `${Math.max(0, ink.actualBoundingBoxRight - ink.width) / 100}em`;
    }
    letters.style.setProperty('--fit', 1);
    letters.style.setProperty('--fit', clamp((word.offsetWidth / letters.offsetWidth) * 0.98, 0.26, 0.7).toFixed(3));
  }
}

function sweep(from, to, duration) {
  const start = performance.now();
  (function step(now) {
    if (!intro) return;
    const time = clamp((now - start) / duration, 0, 1);
    drawPen(from + (to - from) * (1 - (1 - time) ** 3));
    if (time < 1) requestAnimationFrame(step);
  })(start);
}

const board = $('#board');
function handTouched() {
  intro = false;
  $('.tools').classList.add('used');
  if (voice && !voice.paused) voice.pause();
}
pen.addEventListener('input', () => {
  handTouched();
  drawPen(Number(pen.value));
});
function penAt(event) {
  const line = $('.line:not([hidden])');
  let value = 0;
  [...line.children].forEach((word, index) => {
    const box = word.getBoundingClientRect();
    const across = (event.clientX - box.left) / box.width;
    const share = clamp(line.lang === 'hi' ? across : 1 - across, 0, 1);
    if (event.clientY > box.bottom) value = index + 1;
    else if (event.clientY >= box.top && share > 0) value = index + share;
  });
  handTouched();
  drawPen(value);
}
board.addEventListener('pointerdown', (event) => {
  board.setPointerCapture(event.pointerId);
  penAt(event);
});
board.addEventListener('pointermove', (event) => {
  if (board.hasPointerCapture(event.pointerId)) penAt(event);
});

for (const button of $$('[data-line]')) {
  button.addEventListener('click', () => {
    const swap = () => {
      for (const line of lines) line.hidden = line.lang !== button.dataset.line;
      pen.dir = button.dataset.line === 'hi' ? 'ltr' : 'rtl';
      $('.beads').dir = pen.dir;
      fitLetters();
      for (const other of $$('[data-line]')) other.ariaPressed = String(other === button);
    };
    if (document.startViewTransition && !calm) document.startViewTransition(swap).ready.catch(() => {});
    else swap();
  });
}

/** Position of the pen while the line is being spoken. */
function wordAt(words, time) {
  const index = words.findLastIndex(([start]) => start <= time);
  if (index < 0) return 0;
  const [start, end] = words[index];
  return index + clamp((time - start) / Math.max(0.08, end - start), 0, 1);
}

function follow(audio, draw) {
  (function step() {
    draw(audio.currentTime);
    if (!audio.paused) requestAnimationFrame(step);
  })();
}

function startHero(main) {
  for (const line of lines) {
    [...line.children].forEach((word, index) => {
      const dots = make('span', 'dots');
      dots.ariaHidden = 'true';
      const [start, end] = main.words[index];
      const count = Math.max(1, Math.round((end - start) / 0.12));
      for (let dot = 0; dot < count; dot++) dots.append(scatter(make('i'), 0.2, 0.16, 80));
      word.append(dots);
    });
  }
  const beads = make('span', 'beads');
  beads.dir = pen.dir;
  beads.ariaHidden = 'true';
  for (const [start, end] of main.words) {
    const group = make('span');
    for (let bead = Math.max(1, Math.round((end - start) / 0.12)); bead > 0; bead--) group.append(scatter(make('i'), 0.12, 0.3, 80));
    beads.append(group);
  }
  pen.before(beads);
  voice = new Audio('audio/main.mp3');
  voice.preload = 'none';
  hear.addEventListener('click', () => {
    if (!voice.paused) return voice.pause();
    intro = false;
    $('.tools').classList.add('used');
    takeOver(() => voice.pause());
    voice.currentTime = 0;
    voice.play();
  });
  voice.addEventListener('play', () => {
    setButton(hear, true, 'Hear it told');
    follow(voice, (time) => {
      if (voice.paused) return;
      const beat = main.beat[Math.floor((time / main.seconds) * main.beat.length)] ?? 0;
      board.style.setProperty('--amp', beat);
      drawPen(wordAt(main.words, time));
    });
  });
  voice.addEventListener('pause', () => setButton(hear, false, 'Hear it told'));
  voice.addEventListener('ended', () => drawPen(12));
}

document.fonts.ready.then(() => {
  fitLetters();
  if (calm) drawPen(REST);
  else sweep(0, REST, 2600);
});

/* Dots fall into place once, when their row is first seen. */
const seen = new IntersectionObserver((entries) => {
  for (const { target, isIntersecting } of entries) {
    if (!isIntersecting) continue;
    target.classList.remove('wait');
    seen.unobserve(target);
  }
}, { threshold: 0.4 });
function landLater(element) {
  if (calm || element.getBoundingClientRect().top < innerHeight) return;
  element.classList.add('wait');
  seen.observe(element);
}

/* Moods */

const MOODS = [
  ['main', 'Warm storyteller'], ['soft', 'Soft and close'], ['lively', 'Lively and smiling'],
  ['reverent', 'Respectful'], ['calm', 'Calm and matter-of-fact'], ['tense', 'Suspense'],
  ['mocking', 'Teasing'], ['intense', 'Loud and outraged'],
];

function buildMoods(moods) {
  const said = [...lines[0].children].map((word) => {
    const copy = make('span', '', $('.whole', word).textContent);
    copy.lang = word.lang || 'ur';
    return copy;
  });
  $('#said').append(...said);
  const longest = Math.max(...MOODS.map(([style]) => moods[style].seconds));
  for (const [style, label] of MOODS) {
    const { seconds, beat, words } = moods[style];
    const button = make('button');
    button.type = 'button';
    button.innerHTML = '<svg aria-hidden="true"><use href="#play"/></svg>';
    const row = make('span', 'beat');
    row.style.width = `${(seconds / longest) * 100}%`;
    beat.forEach((level, index) => {
      const dot = make('i');
      dot.style.setProperty('--s', (0.16 + level * 0.84).toFixed(2));
      dot.style.setProperty('--n', index);
      row.append(dot);
    });
    button.append(make('b', '', label), row, make('span', '', `${seconds.toFixed(1)} s`));
    const audio = new Audio(`audio/${style}.mp3`);
    audio.preload = 'none';
    button.ariaPressed = 'false';
    const show = (playing) => {
      setButton(button, playing);
      button.classList.toggle('on', playing);
      button.ariaPressed = String(playing);
    };
    button.addEventListener('click', () => {
      if (!audio.paused) return audio.pause();
      takeOver(() => audio.pause());
      audio.currentTime = 0;
      audio.play();
    });
    audio.addEventListener('play', () => {
      show(true);
      follow(audio, (time) => {
        const passed = (time / seconds) * beat.length;
        [...row.children].forEach((dot, index) => dot.classList.toggle('hit', !audio.paused && index < passed));
        said.forEach((word, index) => word.classList.toggle('hit', !audio.paused && time >= words[index][0]));
      });
    });
    audio.addEventListener('pause', () => {
      show(false);
      for (const lit of [...row.children, ...said]) lit.classList.remove('hit');
    });
    const item = make('li');
    item.append(button);
    $('#mood-list').append(item);
    landLater(item);
  }
}

/* Episode: three stems that start together, so each can be muted while it plays. */

const MEANINGS = [
  'In old Lahore there was a man who sold moonlight in bottles.',
  'Word of it reached the oldest teacher in the neighbourhood, whom everyone respected.',
  'The next evening the whole street filled up! Children climbed the walls, and people peered down from the rooftops.',
  'The seller smiled. “Only the wise can see this moonlight.”',
  'The teacher picked up a bottle, and slowly, slowly opened its lid.',
  'Nothing happened. The bottle was empty.',
  '“You have let all my moonlight out!” he screamed.',
  'The teacher looked at the sky and said, “Child, the moonlight belongs to everyone.”',
];
const TRACKS = [
  ['voice', 'Voice', 'Recorded and checked line by line'],
  ['effects', 'Sound effects', 'Found from their description'],
  ['hum', 'Hum', 'The narrator’s own voice. No instruments'],
];

function buildEpisode(story, moods) {
  const names = Object.fromEntries(moods);
  const stage = $('.stage');
  const seek = $('#seek');
  const tell = $('#tell');
  const gains = {};
  const muted = new Set();
  let context;
  let buffers;
  let sources = [];
  let position = 0;
  let startedAt = 0;
  let playing = false;
  let shown = -1;

  function showLine(index) {
    if (index === shown) return;
    const line = story.lines[index];
    $('#spoken').textContent = line.text;
    $('#meaning').textContent = MEANINGS[index];
    const sheet = $('#sheet');
    sheet.replaceChildren(`Line ${index + 1} of ${story.lines.length}\n`, 'Mood: ', make('b', '', names[line.mood]), '\nSounds: ',
      make('b', '', line.effects.join(', ') || 'none'), '\nCheck: ', make('b', '', `${line.score} of 100`));
    if (shown >= 0 && !calm) {
      stage.classList.remove('swap');
      void stage.offsetWidth;
      stage.classList.add('swap');
    }
    shown = index;
  }

  const canvases = TRACKS.map(([id, label, detail]) => {
    const track = make('div', 'track');
    const button = make('button');
    button.type = 'button';
    button.ariaPressed = 'true';
    button.append(make('i'), make('b', '', label), make('small', '', detail));
    button.addEventListener('click', () => {
      const off = !muted.has(id);
      if (off) muted.add(id);
      else muted.delete(id);
      button.ariaPressed = String(!off);
      if (gains[id]) gains[id].gain.setTargetAtTime(off ? 0 : 1, context.currentTime, 0.04);
    });
    const canvas = make('canvas');
    canvas.ariaHidden = 'true';
    track.append(button, canvas);
    $('#tracks').append(track);
    return [canvas, story[id]];
  });

  function draw() {
    for (const [canvas, levels] of canvases) {
      const { clientWidth: width, clientHeight: height } = canvas;
      const ratio = devicePixelRatio;
      if (canvas.width !== Math.round(width * ratio)) {
        canvas.width = width * ratio;
        canvas.height = height * ratio;
      }
      const pencil = canvas.getContext('2d');
      pencil.setTransform(ratio, 0, 0, ratio, 0, 0);
      pencil.clearRect(0, 0, width, height);
      const count = Math.min(levels.length, Math.floor(width / 7));
      const step = width / count;
      for (let index = 0; index < count; index++) {
        const from = Math.floor((index / count) * levels.length);
        const to = Math.max(from + 1, Math.floor(((index + 1) / count) * levels.length));
        const half = Math.max(1.4, Math.max(...levels.slice(from, to)) * height * 0.48);
        const x = (index + 0.5) * step;
        const wide = Math.min(half, step * 0.62);
        pencil.fillStyle = index / count < position / story.seconds ? '#c22f2f' : '#1d1b38';
        pencil.beginPath();
        pencil.moveTo(x, height / 2 - half);
        pencil.lineTo(x + wide, height / 2);
        pencil.lineTo(x, height / 2 + half);
        pencil.lineTo(x - wide, height / 2);
        pencil.fill();
      }
    }
  }

  const stamp = (time) => `${Math.floor(time / 60)}:${String(Math.floor(time % 60)).padStart(2, '0')}`;
  function show() {
    seek.value = position;
    seek.ariaValueText = stamp(position);
    $('#clock').textContent = `${stamp(position)} / ${stamp(story.seconds)}`;
    showLine(Math.max(0, story.lines.findLastIndex((line) => line.at <= position)));
    draw();
  }

  function stop() {
    if (!playing) return;
    playing = false;
    position = Math.min(story.seconds, context.currentTime - startedAt);
    for (const source of sources) source.stop();
    setButton(tell, false, 'Play the story');
  }

  function start() {
    sources = TRACKS.map(([id], index) => {
      const source = new AudioBufferSourceNode(context, { buffer: buffers[index] });
      source.connect(gains[id]);
      source.start(context.currentTime, position);
      return source;
    });
    startedAt = context.currentTime - position;
    playing = true;
    setButton(tell, true, 'Play the story');
    (function step() {
      if (!playing) return;
      position = context.currentTime - startedAt;
      if (position >= story.seconds) {
        stop();
        position = 0;
        return show();
      }
      show();
      requestAnimationFrame(step);
    })();
  }

  tell.addEventListener('click', async () => {
    if (playing) return stop();
    takeOver(stop);
    try {
      if (!buffers) {
        tell.disabled = true;
        $('span', tell).textContent = 'Loading';
        context = new AudioContext();
        for (const [id] of TRACKS) {
          gains[id] = new GainNode(context, { gain: muted.has(id) ? 0 : 1 });
          gains[id].connect(context.destination);
        }
        buffers = await Promise.all(TRACKS.map(async ([id]) => {
          const response = await fetch(`audio/story-${id}.mp3`);
          if (!response.ok) throw new Error(response.status);
          return context.decodeAudioData(await response.arrayBuffer());
        }));
      }
      await context.resume();
      start();
    } catch {
      buffers = undefined;
      $('span', tell).textContent = 'It did not load. Try again';
    } finally {
      tell.disabled = false;
    }
  });
  seek.addEventListener('input', () => {
    const wasPlaying = playing;
    stop();
    position = Math.min(Number(seek.value), story.seconds - 0.1);
    show();
    if (wasPlaying) start();
  });
  new ResizeObserver(draw).observe($('#tracks'));
  show();
}

/* Setup */

const ticks = $$('.tick');
for (const tick of ticks) {
  tick.addEventListener('click', () => {
    tick.ariaPressed = String(tick.ariaPressed !== 'true');
    const left = ticks.filter((other) => other.ariaPressed !== 'true').length;
    $('#done').textContent = ['Your narrator is ready. If it tells your story well, give Raavi a star.', 'One step left.', 'Two steps left.', ''][left];
  });
}
$('#copy').addEventListener('click', async ({ target }) => {
  try {
    await navigator.clipboard.writeText($('#clone').textContent);
    target.textContent = 'Copied';
  } catch {
    getSelection().selectAllChildren($('#clone'));
    target.textContent = 'Selected, press Ctrl+C';
  }
  setTimeout(() => { target.textContent = 'Copy'; }, 2500);
});

const giant = $('.giant-dots');
for (let index = 0; index < 9; index++) {
  const dot = make('i');
  dot.style.setProperty('--n', index);
  giant.append(dot);
}
landLater(giant);

fetch('audio/data.json').then((response) => response.json()).then(({ moods, story }) => {
  startHero(moods.main);
  if (pen.value >= REST) drawPen(Number(pen.value));
  buildMoods(moods);
  buildEpisode(story, MOODS);
}).catch(() => {
  // Without the recordings, leave out what would do nothing.
  for (const part of [hear, $('#moods'), $('#episode')]) part.hidden = true;
});

fetch('https://api.github.com/repos/devnadeemashraf/raavi').then((response) => response.json()).then(({ stargazers_count: stars }) => {
  if (!stars) return;
  for (const count of $$('.count')) {
    count.textContent = stars.toLocaleString('en');
    count.hidden = false;
  }
}).catch(() => {});
