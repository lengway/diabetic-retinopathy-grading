"use strict";
// The code is after # in the link, so it is not in the address that the server writes to a log.
const token = location.hash.slice(1), button = document.getElementById("connect"), error = document.getElementById("error");
history.replaceState(null, "", "/join");
if (!/^[\w-]{20,}$/.test(token)) {
  document.getElementById("text").textContent = "This device is not connected. On the computer press \"Connect a phone\" and scan the code.";
  button.hidden = true;
}
// A button and not an automatic request: a link preview in a messenger must not use up the code.
button.addEventListener("click", async () => {
  button.disabled = true;
  try {
    const response = await fetch("/api/v1/devices/join", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }) });
    if (response.ok) return location.replace("/");
    error.textContent = (await response.json()).error.message;
  } catch { error.textContent = "There is no connection with the computer."; }
  button.disabled = false;
});
