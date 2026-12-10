You are building the FRONTEND of ScamGym, a 3-person, 3-hour project that judges will play themselves.
First read CONTRACT.md and follow it exactly. Show me a short plan, then build.

You may create or edit ONLY: templates/index.html, static/app.js, static/style.css.
Plain HTML, CSS and JavaScript. No frameworks or libraries. Google Fonts is allowed, with a system fallback.
Until the backend is ready, support ?mock=1 with fake data in app.js.

Look: a cyber "training gym". Dark, high contrast, one electric accent, red for scam, green for genuine.
Bold display type. It should feel like a game, not a college form. Must work on a phone and a projector.

Screens (single page)
1. Start: title, "Can you spot the scam?", name, English/Hinglish toggle, Play button,
   "Use made-up details only".
2. Chat: looks like a real messaging app. Incoming "unknown number" header, typing indicator with a
   natural delay, replies-left counter, 90-second timer, large TRUST and BLOCK buttons always visible.
   At must_decide or time up, disable typing and force a choice.
3. Reveal: full-screen SCAM or GENUINE stamp, right/wrong, animated score count-up, rank.
4. Scam X-ray (the highlight): replay the chat and light up each manipulative line one by one with its
   tactic label; mark the turning point strongly. Add a Skip button. For genuine callers, show why it was safe.
5. Below: advice, "Cyber fraud helpline: 1930", leaderboard, "what fools players" CSS bars from /stats,
   Play again (keeps the name).

Rules
- Insert all chat and name text with textContent, never innerHTML.
- Disable buttons while a request is in flight; show a retry on errors without losing the chat.
- Enter sends. Respect prefers-reduced-motion.
- No fake or real bank logos.
- TRUST and BLOCK are disabled until the player has sent at least one message.
- The 90-second timer pauses while a request is in flight, so slow AI replies don't eat the player's time.
- If shared_sensitive is true, show a warning banner on the Reveal screen even when correct is true:
  "You made the right call in the end, but you had already shared sensitive details."
- For genuine callers, the X-ray shows the chat with a green label and the `advice` text as the explanation.
  Do not invent reasons on the client.
- Mock data must include three results: a scam with shared_sensitive false, a scam with shared_sensitive true,
  and a genuine caller.
- Run the page through the Flask app at / with absolute /static/ paths. Do not open the file directly.
- Take screenshots only if a browser tool is available. Otherwise say so and give a manual test checklist.
- If the timer runs out with zero player messages, do not call /result. Show "Time's up. Try again" with a Play again button.

Finish by running it in mock mode, screenshotting each screen at phone and desktop width, and fixing
whatever looks broken or generic.
