New Color Scheme

---

## 📋 Instruction: Update QR Studio Color Scheme in `styles.py`

### 🎯 Objective
Implement the new semantic color scheme inside `styles.py` using variables, without introducing external CSS files.
Do not modify QR logic, structure, or functionality — only styling.

---

### 🛡️ Safety Rules
- Do **not** rename or remove existing selectors.
- Do **not** touch QR generation or scanning logic.
- Only update color definitions.
- Ensure backward compatibility.

---

### 🧩 Implementation Steps

#### 1. Define Semantic Theme Dictionary
At the top of `styles.py`, create a dictionary for semantic tokens:

```python
THEME = {
    "bg": "#01000d",            # main background
    "bg_alt": "#0c0332",        # alternate background
    "text": "#dfdce8",          # primary text
    "text_muted": "#b5b1c5",    # secondary text
    "primary": "#294ebb",       # primary accent
    "primary_hover": "#7a70a0", # hover accent
    "border": "#494364",        # borders/dividers
    "highlight": "#1770c3",     # alerts/highlights
}
```

#### 2. Apply Tokens to Styles
Replace hardcoded colors with references to `THEME`:

```python
styles = {
    "body": {
        "background": THEME["bg"],
        "color": THEME["text"],
    },
    "button": {
        "background": THEME["primary"],
        "color": THEME["bg"],
        "border": f"1px solid {THEME['primary']}",
    },
    "button:hover": {
        "background": THEME["primary_hover"],
    },
    "input": {
        "background": THEME["bg_alt"],
        "color": THEME["text"],
        "border": f"1px solid {THEME['border']}",
    },
    "placeholder": {
        "color": THEME["text_muted"],
    },
    "preview_area": {
        "background": THEME["bg"],
        "border": f"1px solid {THEME['primary']}",
    },
}
```

#### 3. Keep Existing Logic Untouched
- Do not rename selectors.
- Do not alter QR generation or scanning logic.
- Only swap color values.

---

### ✅ Validation Checklist
- [ ] Confirm all UI elements render correctly.
- [ ] Verify text contrast and readability.
- [ ] Test QR generation/scanning flows.
- [ ] Ensure no console or runtime errors.
- [ ] Ensure no code is broken

---

👉 This keeps all styling inside `styles.py`, avoids external CSS integration issues, and ensures a **risk‑free, elegant update**.

Would you like me to extend this into a **full semantic mapping** for every app component (navigation bar, dropdowns, labels, etc.), so your AI Code Writer can apply it in one go?
