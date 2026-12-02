const telemetry = new WebSocket(`ws://${location.host}/telemetry`);

const topmenu1 = document.getElementById("top1");
const topmenu2 = document.getElementById("top2");
const topmenu3 = document.getElementById("top3");
const topmenu4 = document.getElementById("top4");

const altM = document.getElementById("alt");
const iasM = document.getElementById("ias");
const vsM = document.getElementById("vs");
const qM = document.getElementById("q");

function sendEvent(name, args = []) {
  telemetry.send(JSON.stringify({
    "contains": "event",
    "event": name,
    "args": args
  }));
}

const handlers = {
  ticktele(msg) {
    
  }
}

function btnOn (btn) {
  btn.classList.add("is-on");
}
function btnOff (btn) {
  btn.classList.remove("is-on");
}

topmenu1.addEventListener('click', () => {
  topmenu1.classList.toggle('is-on');

})
topmenu2.addEventListener('click', () => {
  topmenu2.classList.toggle('is-on');

})
topmenu3.addEventListener('click', () => {
  topmenu3.classList.toggle('is-on');
  btnOn(topmenu4);

})
topmenu4.addEventListener('click', () => {
  if (!topmenu4.classList.contains("is-on")) return;
  topmenu4.classList.toggle('is-on');

})

telemetry.onmessage = (event) => {
  let msg;
  try {
    msg = JSON.parse(event.data);
  } catch {
    return;
  }
    
};