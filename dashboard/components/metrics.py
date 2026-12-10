import streamlit as st

def render_cyber_badge(text: str, color: str = "#00FF41", bg_color: str = "rgba(0, 255, 65, 0.1)"):
    return f"""
    <span style="
        background-color: {bg_color};
        color: {color};
        border: 1px solid {color};
        padding: 3px 8px;
        border-radius: 4px;
        font-family: 'Courier New', monospace;
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
    ">{text}</span>
    """

def render_stat_card(label: str, value: str, subvalue: str = "", color: str = "#00FF41", border_color: str = "#222222"):
    return f"""
    <div style="
        background-color: #0c0c0c;
        border: 1px solid {border_color};
        border-left: 4px solid {color};
        border-radius: 6px;
        padding: 14px 18px;
        margin-bottom: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.5);
    ">
        <div style="color: #888888; font-size: 0.75rem; text-transform: uppercase; font-family: monospace; letter-spacing: 1.5px; margin-bottom: 4px;">
            {label}
        </div>
        <div style="color: {color}; font-size: 1.85rem; font-weight: 800; font-family: monospace; line-height: 1.2;">
            {value}
        </div>
        {f'<div style="color: #666666; font-size: 0.75rem; font-family: monospace; margin-top: 4px;">{subvalue}</div>' if subvalue else ''}
    </div>
    """
