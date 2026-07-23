from .theme import Colors

GLOBAL_STYLE = f"""
QWidget {{
    background-color: {Colors.BASE};
    color: {Colors.TEXT};
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}}

/* Cards */
QFrame[class="card"] {{
    background-color: {Colors.MANTLE};
    border-radius: 12px;
    border: 1px solid {Colors.SURFACE0};
    padding: 20px;
}}
QFrame[class="card"]:hover {{
    border: 1px solid {Colors.SURFACE1};
    background-color: {Colors.SURFACE0};
}}

/* Intent Cards (selectable) */
QFrame[class="intent_card"] {{
    background-color: {Colors.MANTLE};
    border-radius: 12px;
    border: 2px solid {Colors.SURFACE0};
    padding: 20px;
}}
QFrame[class="intent_card"]:hover {{
    border: 2px solid {Colors.BLUE};
    background-color: {Colors.SURFACE0};
}}
QFrame[class="intent_card_selected"] {{
    background-color: {Colors.SURFACE0};
    border-radius: 12px;
    border: 2px solid {Colors.GREEN};
    padding: 20px;
}}

/* Labels */
QLabel[class="title"] {{
    font-size: 28px;
    font-weight: bold;
    color: {Colors.LAVENDER};
}}
QLabel[class="subtitle"] {{
    font-size: 16px;
    color: {Colors.SUBTEXT0};
}}
QLabel[class="card_title"] {{
    font-size: 18px;
    font-weight: bold;
    color: {Colors.TEXT};
}}
QLabel[class="card_desc"] {{
    font-size: 14px;
    color: {Colors.SUBTEXT0};
}}
QLabel[class="success"] {{
    color: {Colors.GREEN};
}}
QLabel[class="warning"] {{
    color: {Colors.YELLOW};
}}
QLabel[class="danger"] {{
    color: {Colors.RED};
}}
QLabel[class="info"] {{
    color: {Colors.BLUE};
}}

/* Buttons */
QPushButton {{
    background-color: {Colors.SURFACE0};
    color: {Colors.TEXT};
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: 500;
    border: 1px solid {Colors.SURFACE1};
}}
QPushButton:hover {{
    background-color: {Colors.SURFACE1};
}}
QPushButton:pressed {{
    background-color: {Colors.SURFACE2};
}}
QPushButton[class="primary"] {{
    background-color: {Colors.BLUE};
    color: {Colors.BASE};
    border: none;
    font-weight: bold;
}}
QPushButton[class="primary"]:hover {{
    background-color: {Colors.LAVENDER};
}}
QPushButton[class="primary"]:pressed {{
    background-color: {Colors.MAUVE};
}}
QPushButton[class="danger"] {{
    background-color: {Colors.MAROON};
    color: {Colors.BASE};
    border: none;
}}
QPushButton[class="danger"]:hover {{
    background-color: {Colors.RED};
}}

/* Progress Bar */
QProgressBar {{
    border: none;
    border-radius: 6px;
    background-color: {Colors.SURFACE0};
    text-align: center;
    color: {Colors.TEXT};
}}
QProgressBar::chunk {{
    background-color: {Colors.BLUE};
    border-radius: 6px;
}}
"""
