Write a complete, player-friendly README.md for my GitHub repository `dani685322/Unknown-Hotel`.

Project details:
- Title: Unknown-Hotel
- Description: A procedurally generated multiplayer horror-survival game built with Three.js and Colyseus. Survive 100 doors of dynamic rooms, sound-hunting entities (Rush, Ambush, Screech, Figure), scarce loot, and five unlockable classes.
- Tech stack: Three.js (3D rendering), Colyseus (multiplayer networking)
- License: MIT License

Goal:
Create a clean, ready-to-publish README.md so players can immediately understand what the game is and start playing right away. Format with clear Markdown headings and code blocks, avoid unnecessary placeholders, and include two easy launch options:

1. **Option 1: Play via GitHub Codespaces (Easiest — No local setup)**
   - Click the green **Code** button on the repository page
   - Switch to the **Codespaces** tab and click **Create codespace on main**
   - Once the editor loads, open the terminal (if it isn't already open) and run `npm install` followed by `npm run dev` (with a brief note that if the start script differs, use `npm start`)
   - Click the popup link (or check the **Ports** tab) to open the running game in the browser

2. **Option 2: Play via ZIP Download (Local)**
   - Click the green **Code** button on the repository page and select **Download ZIP**
   - Extract/unzip the downloaded folder (`Unknown-Hotel-main`)
   - Open a terminal inside the extracted folder (make sure Node.js v18+ is installed)
   - Run `npm install`
   - Run `npm run dev` (with a brief note that if the start script differs, use `npm start`)
   - Open the local URL printed in the terminal in a web browser
