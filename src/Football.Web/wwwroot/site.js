// The title race chart asks for the box of the chart, to turn a pointer position into a match number.
window.footballChartRect = function (id) {
  const r = document.getElementById(id).getBoundingClientRect();
  return [r.left, r.top, r.width, r.height];
};

// Browser storage, theme variables, file download and the dark mode check, for the local tabs.
window.footballStore = {
  get: k => { try { return window.localStorage.getItem(k); } catch (e) { return null; } },
  set: (k, v) => { try { window.localStorage.setItem(k, v); return true; } catch (e) { return false; } },
};
window.footballTheme = (vars, scheme) => {
  const r = document.documentElement;
  for (const k in vars) r.style.setProperty(k, vars[k]);
  r.style.colorScheme = scheme;
};
window.footballIsDark = () => window.matchMedia('(prefers-color-scheme: dark)').matches;
window.footballWatchDark = ref => window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => ref.invokeMethodAsync('SystemModeChanged'));
window.footballDownload = (name, text) => {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
window.footballConfirm = text => window.confirm(text);
