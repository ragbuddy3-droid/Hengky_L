// pm2 processes for the VPS. Ports 7100/7200 stay clear of the 3000/5000/8000 ranges already in use there.
const path = require("path");

const root = path.join(__dirname, "..");

module.exports = {
  apps: [
    {
      name: "soalnya-backend",
      cwd: path.join(root, "backend"),
      script: ".venv/bin/fastapi",
      // One worker: ingestion and generation run as in-process background tasks on local SQLite/Chroma
      args: "run --host 127.0.0.1 --port 7100",
      interpreter: "none",
    },
    {
      name: "soalnya-frontend",
      cwd: path.join(root, "frontend"),
      script: "node_modules/next/dist/bin/next",
      args: "start -H 127.0.0.1 -p 7200",
      env: { NODE_ENV: "production" },
    },
  ],
};
