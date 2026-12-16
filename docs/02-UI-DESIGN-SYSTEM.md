# 02 — UI / UX Design System (LocalDrop)

## 1. Aesthetic Direction
**Apple-Grade Ultra-Light Glassmorphism** — high-craft translucent surfaces, crisp hairline borders, fluid micro-animations, and automatic Light/Dark adaptation (`prefers-color-scheme`) with zero external CSS frameworks.

## 2. Design Tokens
### Colors
- `--bg-canvas`: `#0B0F19` (Dark) / `#F4F6FA` (Light)
- `--bg-glass`: `rgba(255, 255, 255, 0.08)` (Dark) / `rgba(255, 255, 255, 0.72)` (Light)
- `--border-glass`: `rgba(255, 255, 255, 0.14)` / `rgba(15, 23, 42, 0.08)`
- `--accent-primary`: `#3B82F6` (Electric Blue)
- `--accent-success`: `#10B981` (Emerald)
- `--accent-warning`: `#F59E0B` (Amber)
- `--accent-danger`: `#EF4444` (Coral Red)
- `--text-primary`: `#F8FAFC` / `#0F172A`
- `--text-secondary`: `#94A3B8` / `#475569`

### Typography & Spacing
- **Font Stack:** `-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif`
- **Monospace:** `"SF Mono", "Cascadia Code", Consolas, monospace`
- **Radius:** `20px` (cards), `14px` (buttons/inputs), `999px` (pills)
- **Backdrop Blur:** `blur(20px) saturate(160%)`

## 3. Dual-Mode Responsive Layout
- **Desktop (`>= 768px`):** Two-column Bento layout:
  - Left: Large Glassmorphic Drag-and-Drop Zone + Real-time Upload Queue (MB/s speed, % bar, ETA) + Shared Files List.
  - Right: Scannable QR Code Card + LAN URL + Target Folder Switcher + FTP Bridge Status (`ftp://<ip>:2121`) + Security PIN / Device Trust Controls + Clipboard Sync.
- **Mobile (`< 768px`):** Single-column touch-first layout:
  - Top: Connection status pill + Quick "Send Files" touch button.
  - Middle: Live Clipboard Text Sync box (Send/Copy in one tap).
  - Bottom: Live Instant Download List (files dropped on Desktop appear immediately with one-tap download).

## 4. Accessibility (WCAG 2.2)
- Minimum `44x44px` touch targets on mobile.
- `aria-live="polite"` on transfer progress and connection status.
- Full keyboard navigation (`Tab`, `Enter`/`Space` on dropzone) and visible focus rings.
