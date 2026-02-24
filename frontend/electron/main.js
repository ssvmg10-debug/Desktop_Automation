const { app, BrowserWindow } = require("electron");
const path = require("path");
const fs = require("fs");

const isDev = process.env.NODE_ENV !== "production" || process.env.ELECTRON_DEV;

function createWindow() {
  const iconPath = path.join(__dirname, "..", "public", "icon.png");
  const win = new BrowserWindow({
    width: 1400,
    height: 900,
    webPreferences: { nodeIntegration: false, contextIsolation: true },
    ...(fs.existsSync(iconPath) && { icon: iconPath }),
  });

  if (isDev) {
    win.loadURL("http://localhost:5173");
    win.webContents.openDevTools();
  } else {
    win.loadFile(path.join(__dirname, "..", "dist", "index.html"));
  }
}

app.whenReady().then(createWindow);
app.on("window-all-closed", () => app.quit());
