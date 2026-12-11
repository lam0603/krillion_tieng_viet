const $ = (s) => document.querySelector(s);
const code = document.body.dataset.code, storageKey = 'deep-room-' + code;
let socket, state, settings, me, isHost = false, offset = 0, hintTimer, reconnectTimer, lastTurn;
let seenEvent = null, receivedState = false, feedbackTimer, moodUntil = 0, previousPhase, mapReactionTimer, lastMapTurn, mapFocusTimer, cutawayTimer, lastTopic, emoteFeedTimer, emoteCooldownTimer, battleTimer, battleMorphTimer, battleEmoteTimer;
// The battle stage is decorative; the race lanes remain the authoritative map.
function ensureBattleStage() {
  const race = $('#race');
  if (race.querySelector('.battle-stage')) return;
  const stage = document.createElement('div');
  stage.className = 'battle-stage'; stage.setAttribute('aria-hidden', 'true');
  stage.innerHTML = '<div class="battle-light"></div><div class="battle-depth"></div><div class="battle-island"></div><div class="battle-waterline"></div><div class="battle-speedlines"></div><div class="battle-hero"><span class="battle-aura"></span><span class="battle-ripple"></span><span class="battle-shadow"></span><span class="battle-limb limb-left"></span><span class="battle-limb limb-right"></span><img class="battle-sprite" alt=""><span class="battle-morph"></span><span class="battle-impact"></span><span class="battle-hero-expression"></span><span class="battle-emote"></span></div><img class="battle-enemy" alt=""><span class="battle-bubble bubble-one"></span><span class="battle-bubble bubble-two"></span><span class="battle-bubble bubble-three"></span><div class="battle-hud"><span class="battle-kicker"></span><strong class="battle-name"></strong><span class="battle-health"></span><span class="battle-level"></span><span class="battle-progress"><i></i></span></div><span class="battle-danger">KẺ SĂN ÁP SÁT!</span><span class="battle-callout"></span>';
  race.insertBefore(stage, race.querySelector('.map-legend'));
}
function setBattlePlayer(playerId, keepOldForm = false) {
  const stage = $('#race .battle-stage');
  const player = state?.players.find(p => p.id === playerId);
  const row = Array.from($('#race-paths').children).find(item => item.dataset.player === playerId);
  if (!stage || !player || !row) return;
  const racer = row.querySelector('.racer');
  stage.dataset.player = playerId;
  const image = (keepOldForm && racer.querySelector('.racer-sprite').getAttribute('src')) || racer.dataset.nextImage || racer.querySelector('.racer-sprite').src;
  setBattleForm(stage, image);
  stage.querySelector('.battle-enemy').src = $('#race').dataset.predator;
  stage.querySelector('.battle-name').textContent = player.name;
  stage.querySelector('.battle-health').textContent = '♥'.repeat(Math.max(0, player.lives)) + '♡'.repeat(Math.max(0, settings.lives - player.lives));
  const progress = Math.max(0, player.progress || 0), target = settings.target || 6;
  stage.querySelector('.battle-level').textContent = settings.mode === 'endless' ? `${progress} BƯỚC · SINH TỒN` : `${progress}/${target} BƯỚC · TIẾN HÓA`;
  stage.querySelector('.battle-progress i').style.transform = `scaleX(${settings.mode === 'endless' ? 0 : Math.min(1, progress / target)})`;
  stage.classList.toggle('battle-endless', settings.mode === 'endless');
  stage.querySelector('.battle-kicker').textContent = state.phase === 'finished' ? (state.winner === playerId ? 'NHÀ VÔ ĐỊCH' : 'KẾT THÚC') : playerId === state.turn ? 'ĐẾN LƯỢT' : 'HÀNH ĐỘNG';
  stage.classList.toggle('battle-eliminated', player.lives <= 0);
  stage.classList.toggle('battle-win-pose', state.phase === 'finished' && state.winner === playerId);
}
function setBattleForm(stage, image) {
  stage.querySelector('.battle-sprite').src = image;
  const race = $('#race');
  stage.dataset.form = image === race.dataset.frog ? 'frog' : image === race.dataset.human ? 'human' : 'fish';
}
function showBattleAction(playerId, kind, label, clutch = false) {
  const stage = $('#race .battle-stage'); if (!stage) return;
  clearTimeout(battleTimer); clearTimeout(battleMorphTimer);
  const row = Array.from($('#race-paths').children).find(item => item.dataset.player === playerId);
  const racer = row?.querySelector('.racer');
  const oldForm = racer?.querySelector('.racer-sprite').getAttribute('src');
  const nextForm = racer?.dataset.nextImage;
  const transforming = Boolean(oldForm && nextForm && oldForm !== nextForm);
  setBattlePlayer(playerId, transforming);
  const won = kind === 'correct' && state.phase === 'finished' && state.winner === playerId;
  const out = kind === 'timeout' && state.players.find(p => p.id === playerId)?.lives <= 0;
  const action = won ? 'victory' : out ? 'defeat' : kind;
  stage.classList.remove('battle-correct', 'battle-wrong', 'battle-timeout', 'battle-victory', 'battle-defeat', 'battle-evolving', 'battle-clutch');
  stage.querySelector('.battle-callout').textContent = label || (clutch && action === 'correct' ? 'THOÁT HIỂM!' : {correct:'BỨT PHÁ!', wrong:'CHƯA ĐÚNG!', timeout:'−1 MÁU!', victory:'CHIẾN THẮNG!', defeat:'BỊ LOẠI!'}[action]);
  stage.querySelector('.battle-hero-expression').textContent = {correct:'✦', wrong:'?', timeout:'!', victory:'★', defeat:'×'}[action];
  void stage.offsetWidth; stage.classList.add('battle-' + action);
  if (clutch && action === 'correct') stage.classList.add('battle-clutch');
  if (transforming) {
    stage.classList.add('battle-evolving');
    const delay = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 650;
    battleMorphTimer = setTimeout(() => {
      if (stage.dataset.player === playerId) setBattleForm(stage, nextForm);
    }, delay);
  }
  battleTimer = setTimeout(() => {
    stage.classList.remove('battle-' + action, 'battle-evolving', 'battle-clutch');
    if (state?.phase === 'playing') setBattlePlayer(state.turn);
    else if (state?.phase === 'finished' && state.winner) setBattlePlayer(state.winner);
  }, 2200);
}
function react(mood, label, message, emote, duration = 2400) {
  const map = $('#race'); map.classList.remove('react-correct', 'react-wrong', 'react-timeout');
  void map.offsetWidth; map.classList.add('react-' + mood);
  clearTimeout(mapReactionTimer);
  mapReactionTimer = setTimeout(() => map.classList.remove('react-' + mood), duration);
}
function refreshStage(urgent = false) { $('#race').classList.toggle('race-urgent', urgent); }
function renderMap(resetRound = false) {
  ensureBattleStage();
  const root = $('#race-paths'), race = $('#race'), target = settings.target || 6;
  const endless = settings.mode === 'endless';
  race.querySelector('.battle-stage').classList.toggle('battle-active', state.phase === 'playing');
  const scale = endless ? Math.max(6, ...state.players.map(p => (p.progress || 0) + 1)) : target;
  race.classList.toggle('is-endless', endless);
  race.querySelector('.race-heading strong').textContent = endless ? 'Sinh tồn giữa đại dương' : 'Hành trình lên bờ';
  race.querySelector('.race-heading .eyebrow').textContent = endless ? 'CUỘC ĐUA SINH TỒN' : 'CUỘC ĐUA TIẾN HÓA';
  $('#race-goal').textContent = endless ? 'SINH TỒN · KHÔNG GIỚI HẠN' : `ĐÍCH · ${target} BƯỚC`;
  const existing = new Map(Array.from(root.children).map(row => [row.dataset.player, row]));
  state.players.forEach((p, index) => {
    let row = existing.get(p.id);
    if (!row) {
      row = document.createElement('div'); row.className = 'race-lane'; row.dataset.player = p.id;
      const name = document.createElement('span'); name.className = 'racer-name';
      const track = document.createElement('div'); track.className = 'racer-track';
      const racer = document.createElement('div'); racer.className = 'racer';
      const sprite = document.createElement('img'); sprite.alt = ''; sprite.className = 'racer-sprite';
      const walking = document.createElement('img'); walking.alt = ''; walking.className = 'racer-walk'; walking.src = race.dataset.humanWalk;
      const badge = document.createElement('span'); badge.className = 'racer-badge';
      const danger = document.createElement('img'); danger.alt = ''; danger.className = 'racer-predator'; danger.src = race.dataset.predator;
      const ring = document.createElement('span'); ring.className = 'racer-ring';
      const sparks = document.createElement('span'); sparks.className = 'racer-sparks'; sparks.textContent = '✦'; sparks.setAttribute('aria-hidden', 'true');
      const splash = document.createElement('span'); splash.className = 'racer-splash';
      const trail = document.createElement('span'); trail.className = 'racer-trail';
      const delta = document.createElement('span'); delta.className = 'racer-delta'; delta.setAttribute('aria-hidden', 'true');
      const transformation = document.createElement('span'); transformation.className = 'racer-transformation'; transformation.setAttribute('aria-hidden', 'true'); transformation.textContent = 'TIẾN HÓA!';
      const expression = document.createElement('span'); expression.className = 'racer-expression'; expression.setAttribute('aria-hidden', 'true');
      const bubbles = document.createElement('span'); bubbles.className = 'racer-bubbles'; bubbles.setAttribute('aria-hidden', 'true');
      const crown = document.createElement('span'); crown.className = 'racer-crown'; crown.setAttribute('aria-hidden', 'true'); crown.textContent = '★';
      const shadow = document.createElement('span'); shadow.className = 'racer-shadow'; shadow.setAttribute('aria-hidden', 'true');
      const emote = document.createElement('span'); emote.className = 'racer-emote'; emote.setAttribute('aria-hidden', 'true');
      racer.append(shadow,trail,ring,splash,sprite,walking,badge,danger,sparks,delta,transformation,expression,bubbles,crown,emote); track.append(racer); row.append(name,track); root.append(row);
    }
    existing.delete(p.id);
    const progress = Math.max(0, p.progress || 0);
    const ratio = Math.min(1, progress / scale), racer = row.querySelector('.racer');
    if (resetRound) {
      clearTimeout(racer.formTimer); clearTimeout(racer.reactionTimer); clearTimeout(racer.emoteTimer);
      delete racer.dataset.nextImage;
      racer.classList.remove('human', 'racer-moved', 'is-transforming', 'reaction-correct', 'reaction-wrong', 'reaction-timeout', 'reaction-victory', 'reaction-defeated', 'emote-cheer', 'emote-tease', 'emote-think', 'emote-oops', 'emote-celebrate');
      racer.style.transition = 'none';
      requestAnimationFrame(() => { racer.style.transition = ''; });
    }
    row.querySelector('.racer-name').textContent = p.name + (p.id === me ? ' · bạn' : '');
    row.classList.toggle('current', p.id === state.turn);
    row.classList.toggle('out', p.lives <= 0);
    row.classList.toggle('victor', state.phase === 'finished' && state.winner === p.id);
    racer.style.left = `${3 + ratio * 87}%`;
    racer.querySelector('.racer-badge').textContent = p.lives <= 0 ? '×' : endless ? `${progress} bước` : `${progress}/${target}`;
    const fish = [race.dataset.fish, race.dataset.fishBlue, race.dataset.fishPink, race.dataset.fishGreen][index % 4];
    const human = !endless && ratio >= 1;
    const image = human ? race.dataset.human : !endless && ratio >= .5 ? race.dataset.frog : fish;
    const wasProgress = row.dataset.progress;
    const progressed = !resetRound && wasProgress !== undefined && Number(wasProgress) !== progress;
    const sprite = racer.querySelector('.racer-sprite');
    const formChanged = sprite.getAttribute('src') && sprite.getAttribute('src') !== image;
    // Keep the old form during the first half of the swim, then reveal the new one.
    if (racer.dataset.nextImage !== image) {
      clearTimeout(racer.formTimer);
      racer.dataset.nextImage = image;
      const applyForm = () => { sprite.src = image; racer.classList.toggle('human', human); };
      if (progressed && formChanged && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        racer.querySelector('.racer-transformation').textContent = progress > Number(wasProgress) ? 'TIẾN HÓA!' : 'LÙI LẠI!';
        racer.classList.remove('is-transforming'); void racer.offsetWidth;
        racer.classList.add('is-transforming');
        racer.formTimer = setTimeout(applyForm, 650);
      } else { racer.classList.remove('is-transforming'); applyForm(); }
    }
    if (progressed) {
      racer.classList.remove('racer-moved'); void racer.offsetWidth; racer.classList.add('racer-moved');
    }
    row.dataset.progress = progress;
    row.setAttribute('aria-label', endless ? `${p.name}: ${progress} bước, còn ${p.lives} máu` : `${p.name}: ${progress} trên ${target} bước, còn ${p.lives} máu`);
  });
  existing.forEach(row => row.remove());
  // A fresh event first shows its actor; showEvent then follows the new turn.
  const freshEvent = state.event?.id && state.event.id !== seenEvent && receivedState;
  if (!freshEvent) {
    const stage = race.querySelector('.battle-stage');
    if (resetRound) { clearTimeout(battleTimer); clearTimeout(battleMorphTimer); stage.classList.remove('battle-correct','battle-wrong','battle-timeout','battle-victory','battle-defeat','battle-evolving','battle-win-pose'); }
    if (![...stage.classList].some(cls => ['battle-correct','battle-wrong','battle-timeout','battle-victory','battle-defeat'].includes(cls))) {
      setBattlePlayer(state.turn || state.winner || state.players[0]?.id);
    }
  }
  if (!freshEvent && state.phase === 'playing' && state.turn && state.turn !== lastMapTurn) {
    focusMapPlayer(state.turn);
  }
  lastMapTurn = state.turn;
}
function focusMapPlayer(playerId) {
  const root = $('#race-paths');
  const row = Array.from(root.children).find(item => item.dataset.player === playerId);
  const map = root.parentElement;
  if (!row || map.scrollHeight <= map.clientHeight) return;
  const top = Math.max(0, row.offsetTop - (map.clientHeight - row.offsetHeight) / 2);
  map.scrollTo({top, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
}
function animateRacer(playerId, kind) {
  const row = Array.from($('#race-paths').children).find(item => item.dataset.player === playerId);
  if (!row) return;
  const racer = row.querySelector('.racer');
  for (const cls of ['reaction-correct', 'reaction-wrong', 'reaction-timeout']) racer.classList.remove(cls);
  void racer.offsetWidth;
  racer.classList.add('reaction-' + kind);
  const delta = racer.querySelector('.racer-delta');
  const expression = racer.querySelector('.racer-expression');
  const player = state.players.find(p => p.id === playerId);
  racer.classList.toggle('reaction-defeated', kind === 'timeout' && player?.lives <= 0);
  expression.textContent = kind === 'correct' ? '✦' : kind === 'timeout' ? '!' : '?';
  delta.textContent = kind === 'correct' ? '+1 BƯỚC' : kind === 'timeout' ? '−1 MÁU' : 'THỬ LẠI';
  racer.classList.toggle('reaction-victory', kind === 'correct' && state.phase === 'finished' && state.winner === playerId);
  clearTimeout(racer.reactionTimer);
  racer.reactionTimer = setTimeout(() => { racer.classList.remove('reaction-' + kind, 'reaction-victory', 'reaction-defeated', 'is-transforming'); }, 2300);
}
function showEmote(event) {
  const feed = $('#emote-feed');
  feed.textContent = `${event.emoji} ${event.name}: ${event.text}`;
  feed.hidden = false;
  animateAgain(feed, 'emote-pop');
  clearTimeout(emoteFeedTimer);
  emoteFeedTimer = setTimeout(() => { feed.hidden = true; }, 3200);
  const row = Array.from($('#race-paths').children).find(item => item.dataset.player === event.actor);
  const stage = $('#race .battle-stage');
  if (stage?.dataset.player === event.actor) {
    stage.querySelector('.battle-emote').textContent = event.emoji;
    stage.classList.remove('battle-emoting'); void stage.offsetWidth; stage.classList.add('battle-emoting');
    clearTimeout(battleEmoteTimer);
    battleEmoteTimer = setTimeout(() => stage.classList.remove('battle-emoting'), 2200);
  }
  if (!row) return;
  const racer = row.querySelector('.racer');
  const bubble = racer.querySelector('.racer-emote');
  bubble.textContent = event.emoji;
  const emoteClasses = ['emote-cheer', 'emote-tease', 'emote-think', 'emote-oops', 'emote-celebrate'];
  racer.classList.remove(...emoteClasses);
  void racer.offsetWidth;
  const gesture = {think:'emote-think', oops:'emote-oops', celebrate:'emote-celebrate', ready:'emote-celebrate'}[event.code]
    || (['tease', 'hurry', 'laugh'].includes(event.code) ? 'emote-tease' : 'emote-cheer');
  racer.classList.add(gesture);
  clearTimeout(racer.emoteTimer);
  racer.emoteTimer = setTimeout(() => racer.classList.remove(...emoteClasses), 2500);
}
function showCutaway(playerId, kind) {
  const row = Array.from($('#race-paths').children).find(item => item.dataset.player === playerId);
  const player = state?.players.find(item => item.id === playerId);
  if (!row || !player) return;
  const stage = $('#action-cutaway');
  const won = kind === 'correct' && state.phase === 'finished' && state.winner === playerId;
  const eliminated = kind === 'timeout' && player.lives <= 0;
  const variant = won ? 'win' : eliminated ? 'out' : kind;
  const racer = row.querySelector('.racer');
  stage.querySelector('.cutaway-actor').src = racer.dataset.nextImage || racer.querySelector('.racer-sprite').src;
  stage.querySelector('.cutaway-hunter').src = $('#race').dataset.predator;
  stage.querySelector('.cutaway-label').textContent = {win:'VỀ ĐÍCH!', correct:'BỨT PHÁ!', wrong:'THỬ LẠI NÀO!', timeout:'NGUY HIỂM!', out:'BỊ LOẠI!'}[variant];
  stage.querySelector('.cutaway-name').textContent = player.name;
  stage.querySelector('.cutaway-symbol').textContent = {win:'★', correct:'+1', wrong:'?', timeout:'−1 ♥', out:'−1 ♥'}[variant];
  stage.hidden = false;
  stage.className = 'action-cutaway cutaway-' + variant;
  void stage.offsetWidth;
  stage.classList.add('cutaway-show');
  clearTimeout(cutawayTimer);
  cutawayTimer = setTimeout(() => { stage.hidden = true; }, 2500);
}
function send(payload) { if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify(payload)); }
function animateAgain(element, name) {
  element.classList.remove(name);
  void element.offsetWidth;
  element.classList.add(name);
}
function showEvent(event, clutch = false) {
  clearTimeout(mapFocusTimer);
  focusMapPlayer(event.actor);
  animateRacer(event.actor, event.kind);
  showBattleAction(event.actor, event.kind, undefined, clutch);
  showCutaway(event.actor, event.kind);
  if (event.actor === me) {
    // The actor has finished the turn; bring their animation into view without interrupting another player.
    $('#race').scrollIntoView({block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
  }
  if (state.phase === 'playing' && state.turn !== event.actor) {
    mapFocusTimer = setTimeout(() => {
      if (state?.phase === 'playing' && state.event?.id === event.id) focusMapPlayer(state.turn);
    }, 1800);
  }
  const banner = $('#event-feedback');
  banner.className = 'event-feedback ' + (event.kind === 'correct' ? 'correct' : 'timeout');
  banner.querySelector('.event-icon').textContent = event.kind === 'correct' ? '✦' : '♥';
  $('#event-text').textContent = event.kind === 'correct'
    ? `${event.player} trả lời đúng: ${event.answer}`
    : `${event.player} hết giờ · mất 1 máu`;
  banner.hidden = false;
  react(event.kind === "correct" ? "correct" : "timeout", event.kind === "correct" ? "TUYỆT VỜI!" : "HẾT GIỜ!", event.kind === "correct" ? "Một câu trả lời xuất sắc!" : "Ôi không! Một người chơi mất máu!", event.kind === "correct" ? "★" : "!");
  animateAgain(banner, 'event-enter');
  animateAgain($('.game-card'), event.kind === 'correct' ? 'flash-correct' : 'flash-timeout');
  clearTimeout(feedbackTimer);
  feedbackTimer = setTimeout(() => { banner.hidden = true; }, 3200);
}
function connect() {
  socket = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws/room/' + code + '/');
  socket.onopen = () => { $('#connection').textContent = 'ĐÃ KẾT NỐI'; const token = localStorage.getItem(storageKey); if (token) send({type:'join', token}); else $('#join-panel').hidden = false; };
  socket.onclose = () => { $('#connection').textContent = 'MẤT KẾT NỐI'; $('#send').disabled = true; reconnectTimer = setTimeout(connect, 1500); };
  socket.onmessage = ({data}) => {
    const msg = JSON.parse(data);
    if (msg.type === 'joined') { localStorage.setItem(storageKey, msg.token); $('#join-panel').hidden = true; $('#game-panel').hidden = false; $('#error').textContent = ''; }
    if (msg.type === 'error') $('#error').textContent = msg.message;
    if (msg.type === 'emote') showEmote(msg);
    if (msg.type === 'answer_error') {
      const feedback = $('#answer-feedback'); feedback.textContent = msg.message; feedback.hidden = false;
      animateRacer(me, 'wrong');
      showBattleAction(me, 'wrong', msg.message.includes('đã được dùng') ? 'ĐÃ DÙNG!' : undefined);
      showCutaway(me, 'wrong');
      react('wrong', 'CHƯA CHÍNH XÁC', 'Thử đáp án khác nhé, bạn vẫn còn thời gian!', '!', 1600);
      $('#answer').setAttribute('aria-invalid', 'true'); animateAgain($('#answer-form'), 'answer-shake');
      $('#answer').focus({preventScroll:true});
    }
    if (msg.type === 'hint' && msg.text === $('#answer').value && state?.turn === me) { const hint = $('#hint'); hint.hidden = !msg.value; hint.textContent = msg.value ? 'Gợi ý: ' + msg.value + ' ↗' : ''; }
    if (msg.type === 'state') {
      const clutch = msg.state.event?.kind === 'correct' && state?.phase === 'playing' && state.turn === msg.state.event.actor && $('#race').classList.contains('race-urgent');
      state = msg.state; settings = msg.settings; me = msg.you; isHost = msg.is_host; offset = msg.server_time - Date.now()/1000;
      render();
      if (!state.event) { $('#event-feedback').hidden = true; clearTimeout(feedbackTimer); clearTimeout(mapFocusTimer); clearTimeout(cutawayTimer); $('#action-cutaway').hidden = true; moodUntil = 0; refreshStage(); }
      if (state.event?.id && state.event.id !== seenEvent) {
        if (receivedState) showEvent(state.event, clutch);
        seenEvent = state.event.id;
      }
      receivedState = true;
    }
  };
}
$('#join-form').addEventListener('submit', e => { e.preventDefault(); send({type:'join', name:$('#join-name').value}); });
$('#start').onclick = $('#restart').onclick = () => send({type:'start'});
$('#answer-form').addEventListener('submit', e => {
  e.preventDefault();
  const input = $('#answer');
  if (state?.phase === 'playing' && state.turn === me && input.value.trim() && socket?.readyState === WebSocket.OPEN) {
    send({type:'answer', text:input.value}); $('#hint').hidden = true;
  }
});
function queueHint(value) {
  clearTimeout(hintTimer);
  if (state?.phase === 'playing' && state.turn === me && value.trim().length >= 3) {
    hintTimer = setTimeout(() => { if (state?.turn === me && $('#answer').value === value) send({type:'hint', text:value}); }, 600);
  }
}
$('#answer').addEventListener('input', e => { $('#hint').hidden = true; $('#answer-feedback').hidden = true; e.target.removeAttribute('aria-invalid'); queueHint(e.target.value); });
$('#hint').onclick = () => { $('#answer').value = $('#hint').textContent.replace(/^Gợi ý: /, '').replace(/ ↗$/, ''); $('#hint').hidden = true; $('#answer-feedback').hidden = true; $('#answer').removeAttribute('aria-invalid'); $('#answer').focus(); };
document.querySelectorAll('[data-emote]').forEach(button => button.addEventListener('click', () => {
  if (socket?.readyState !== WebSocket.OPEN) { $('#emote-cooldown').textContent = 'Đang kết nối lại'; return; }
  send({type:'emote', code:button.dataset.emote});
  document.querySelectorAll('[data-emote]').forEach(item => { item.disabled = true; });
  $('#emote-cooldown').textContent = 'Đợi 2 giây';
  if (state?.phase === 'playing' && state.turn === me) $('#answer').focus({preventScroll:true});
  clearTimeout(emoteCooldownTimer);
  emoteCooldownTimer = setTimeout(() => { document.querySelectorAll('[data-emote]').forEach(item => { item.disabled = false; }); $('#emote-cooldown').textContent = ''; }, 2100);
}));
$('#copy').onclick = async () => { try { await navigator.clipboard.writeText(location.href); $('#copy').textContent = '✓ Đã sao chép link'; } catch { window.prompt('Sao chép link mời:', location.href); } };
function render() {
  document.body.dataset.phase = state.phase;
  const newRound = !!previousPhase && previousPhase !== state.phase && state.phase === 'playing';
  const turnChanged = lastTurn !== state.turn;
  const becameMyTurn = state.phase === 'playing' && state.turn === me && (turnChanged || previousPhase !== 'playing');
  const topicChanged = lastTopic !== undefined && lastTopic !== state.topic;
  const myTurnEnded = previousPhase === 'playing' && lastTurn === me && state.turn !== me;
  if (newRound) window.scrollTo({top: 0, behavior: 'auto'});
  previousPhase = state.phase;
  if (newRound || topicChanged || myTurnEnded || state.phase === 'finished') $('#answer').value = '';
  if (turnChanged || topicChanged) { $('#hint').hidden = true; $('#error').textContent = ''; $('#answer-feedback').hidden = true; $('#answer').removeAttribute('aria-invalid'); clearTimeout(hintTimer); }
  lastTurn = state.turn; lastTopic = state.topic;
  $('#emotes-card').hidden = false;
  $('#join-panel').hidden = true; $('#game-panel').hidden = false;
  $('#waiting').hidden = state.phase !== 'waiting'; $('#playing').hidden = state.phase !== 'playing'; $('#finished').hidden = state.phase !== 'finished';
  $('#phase-label').textContent = {waiting:'PHÒNG CHỜ', playing:'ĐANG CHƠI', finished:'KẾT THÚC'}[state.phase];
  $('#start').hidden = !isHost; $('#wait-host').hidden = isHost; $('#restart').hidden = !isHost;
  $('#player-count').textContent = state.players.length + ' / 16';
  renderMap(newRound);
  const players = $('#players'); players.replaceChildren();
  state.players.forEach((p, i) => { const row = document.createElement('div'); row.className = 'player' + (p.id === state.turn ? ' active' : '') + (p.lives <= 0 ? ' eliminated' : ''); const avatar = document.createElement('span'); avatar.className='avatar'; avatar.textContent = ['✳','✦','✺','✿'][i%4]; const name = document.createElement('span'); name.className='player-name'; name.textContent = p.name + (p.id === me ? ' (bạn)' : ''); const hearts = document.createElement('span'); hearts.className='hearts'; hearts.textContent = '♥'.repeat(p.lives) + '♡'.repeat(settings.lives-p.lives); row.append(avatar,name,hearts); players.append(row); });
  $('#rules').textContent = `${settings.seconds} giây / lượt · ${settings.lives} máu · ${settings.mode === 'endless' ? 'Endless · người cuối cùng thắng' : `Tiến hóa · đích ${settings.target || 6} bước`} · Gợi ý ${settings.hint_chance}% · ${settings.strict_accents ? 'Có phân biệt dấu' : 'Không phân biệt dấu'}`;
  if (state.phase === 'playing') { const turn = state.players.find(p => p.id === state.turn); const myTurn = state.turn === me; $('#turn-name').textContent = myTurn ? '✦ ĐẾN LƯỢT BẠN' : 'LƯỢT CỦA ' + (turn?.name || '').toUpperCase(); $('#topic-title').textContent = state.topic; $('#status').textContent = state.event ? '' : state.message; const player = state.players.find(p => p.id === me); const canPlay = !!player && player.lives > 0;
    $('#answer').disabled = !canPlay; $('#send').disabled = !canPlay || !myTurn || socket?.readyState !== WebSocket.OPEN;
    $('#answer').placeholder = myTurn ? 'Nhập đáp án...' : 'Nhập trước, chờ đến lượt để gửi...';
    $('#answer-help').textContent = !canPlay ? 'Bạn đang theo dõi ván chơi.' : myTurn ? 'Đến lượt bạn! Nhấn Gửi hoặc Enter.' : 'Bạn có thể nhập trước; gửi khi tới lượt. Đáp án sẽ xóa khi đổi chủ đề.'; const used = $('#used-list'); used.replaceChildren(); $('#topic-progress').textContent = `${state.topic_answer_count}/10 đáp án đúng trong lượt chủ đề`; if (!state.used_answers.length) used.textContent = 'Chưa có đáp án nào.'; state.used_answers.forEach(a => { const chip = document.createElement('span'); chip.className='chip'; chip.textContent=a; used.append(chip); }); updateTimer(); }
  if (state.phase === 'playing') { const player = state.players.find(p => p.id === me); $('#eliminated-note').hidden = !player || player.lives > 0; }
  if (state.phase === 'finished') { const player = state.players.find(p => p.id === me); const won = state.winner ? state.winner === me : player?.lives > 0; $('#result-kicker').textContent = won ? '★ CHIẾN THẮNG ★' : 'VÁN CHƠI KẾT THÚC'; $('#winner').textContent = won ? 'Bạn đã chiến thắng!' : 'Hẹn gặp lại ở ván sau!'; $('#result-message').textContent = won ? state.message + ' Thật xuất sắc!' : state.message + ' Cảm ơn bạn đã cùng tham gia!'; $('#time-warning').textContent = ''; }
  refreshStage();
  if (becameMyTurn && state.players.some(p => p.id === me && p.lives > 0)) {
    requestAnimationFrame(() => { if (state?.phase === 'playing' && state.turn === me) { $('#answer').focus({preventScroll:true}); queueHint($('#answer').value); } });
  }
}
function updateTimer() {
  if (state?.phase !== 'playing') return;
  const remaining = Math.max(0, state.deadline - (Date.now()/1000 + offset));
  const seconds = Math.ceil(remaining);
  const urgency = remaining > 0 && remaining <= Math.min(5, settings.seconds * .3);
  const fraction = Math.min(1, remaining / settings.seconds);
  const stage = $('#race .battle-stage');
  if (stage) stage.style.setProperty('--threat', Math.max(0, Math.min(1, 1 - fraction)).toFixed(3));
  $('#timer-number').textContent = seconds;
  $('#timer').style.setProperty('--remaining', `${fraction * 100}%`);
  $('#time-fill').style.transform = `scaleX(${fraction})`;
  $('#playing').classList.toggle('urgent', urgency);
  $('#time-warning').textContent = urgency ? 'SẮP HẾT GIỜ!' : '';
  refreshStage(urgency);
}
setInterval(() => { updateTimer(); if (state?.phase !== 'playing') refreshStage(); }, 100);
connect();
