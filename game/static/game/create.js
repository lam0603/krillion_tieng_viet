const form = document.querySelector('#create-form');
form.addEventListener('change', () => {
  const evolution = form.elements.mode.value === 'evolution';
  document.querySelector('#target-setting').hidden = !evolution;
  form.elements.target.disabled = !evolution;
});
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = form.querySelector('button[type=submit]');
  const error = document.querySelector('#error');
  const data = new FormData(form);
  const topics = data.getAll('topics');
  if (!topics.length) { error.textContent = 'Hãy chọn ít nhất một chủ đề.'; return; }
  button.disabled = true; error.textContent = '';
  try {
    const response = await fetch('/api/rooms/', {method:'POST', headers:{'Content-Type':'application/json', 'X-CSRFToken':data.get('csrfmiddlewaretoken')}, body:JSON.stringify({name:data.get('name'), seconds:data.get('seconds'), lives:data.get('lives'), mode:data.get('mode'), target:data.get('target') || 6, hint_chance:data.get('hint_chance'), strict_accents:data.has('strict_accents'), topics})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Không thể tạo phòng.');
    localStorage.setItem('deep-room-' + result.code, result.token);
    location.href = result.url;
  } catch (e) { error.textContent = e.message || 'Không thể kết nối máy chủ.'; button.disabled = false; }
});
