document.addEventListener("click", (event) => {
  const button = event.target.closest(".run-javascript");
  if (!button) return;

  const form = button.closest(".challenge-form");
  const editor = form.querySelector(".challenge-code");
  const output = form.querySelector(".code-output");
  const code = editor.value;

  if (!code.trim()) {
    output.textContent = "Add JavaScript code before running.";
    return;
  }
  if (code.length > 20000) {
    output.textContent = "Code is limited to 20,000 characters.";
    return;
  }

  form.querySelectorAll(".runner-frame").forEach((frame) => frame.remove());
  const iframe = document.createElement("iframe");
  iframe.className = "runner-frame";
  iframe.setAttribute("sandbox", "allow-scripts");
  iframe.setAttribute("title", "Isolated JavaScript runner");
  iframe.setAttribute("aria-hidden", "true");
  form.appendChild(iframe);

  const encoded = btoa(Array.from(new TextEncoder().encode(code), (byte) => String.fromCharCode(byte)).join(""));
  const runnerScript = `
    const report = (type, text) => parent.postMessage({channel:"skillsetu-js-runner",type,text:String(text).slice(0,2000)},"*");
    const source = new TextDecoder().decode(Uint8Array.from(atob("${encoded}"), character => character.charCodeAt(0)));
    const prefix = "self.console.log=(...v)=>postMessage({kind:'log',text:v.map(String).join(' ')});self.console.error=(...v)=>postMessage({kind:'error',text:v.map(String).join(' ')});self.console.warn=(...v)=>postMessage({kind:'log',text:v.map(String).join(' ')});\\n";
    const worker = new Worker(URL.createObjectURL(new Blob([prefix,source],{type:"text/javascript"})));
    worker.onmessage = event => report(event.data.kind || "log", event.data.text || String(event.data));
    worker.onerror = event => report("error", event.message || "JavaScript error");
    setTimeout(() => { worker.terminate(); report("timeout","Execution stopped at the 1.5 second limit."); },1500);
  `;
  const policy = "default-src 'none'; script-src 'unsafe-inline'; worker-src blob:; connect-src 'none';";
  iframe.srcdoc = `<!doctype html><meta http-equiv="Content-Security-Policy" content="${policy}"><script>${runnerScript}<\/script>`;
  output.textContent = "Running in the isolated browser sandbox…";
  button.disabled = true;

  let timedOut = false;
  const safetyTimer = window.setTimeout(() => {
    timedOut = true;
    output.textContent += "\nRunner stopped.";
    iframe.remove();
    button.disabled = false;
  }, 2000);

  const onMessage = (messageEvent) => {
    if (messageEvent.source !== iframe.contentWindow || messageEvent.origin !== "null") return;
    const data = messageEvent.data;
    if (!data || data.channel !== "skillsetu-js-runner") return;
    if (data.type === "timeout") {
      timedOut = true;
      window.clearTimeout(safetyTimer);
      output.textContent += `\n${data.text}`;
      iframe.remove();
      button.disabled = false;
      window.removeEventListener("message", onMessage);
      return;
    }
    if (data.type === "error") {
      output.textContent += `\nError: ${data.text}`;
    } else {
      output.textContent += `\n${data.text}`;
    }
  };
  window.addEventListener("message", onMessage);
  window.setTimeout(() => {
    if (timedOut) window.removeEventListener("message", onMessage);
  }, 2050);
});
