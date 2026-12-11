"""AI Code Mentor — Interactive 3D Python Learning Workspace.

A Streamlit-based AI programming assistant interface for engineering students
and beginner programmers. Uses clearly labelled sample output previews and
safe static AST inspection only; never executes user-submitted Python code.
"""

from __future__ import annotations

import ast
from datetime import datetime
import hashlib
import html
import json
import os
import re
from typing import Any

import streamlit as st

from ai_service import generate_ai_response

# ---------------------------------------------------------------------------
# Constants & Configuration
# ---------------------------------------------------------------------------
MAX_CODE_CHARS = 8000
DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]
PRACTICE_DIFFICULTIES = ["Beginner", "Intermediate", "Advanced", "Mixed Difficulty"]
PRACTICE_TOTAL_QUESTIONS = 50
PRACTICE_BATCH_SIZE = 10
PRACTICE_NUM_BATCHES = 5

PRIMARY_PAGES = [
    "Home",
    "Explain Code",
    "Find Bugs",
    "Learn Concepts",
    "Practice Problems",
    "Learning History",
]

PAGES = [
    "Home",
    "Explain Code",
    "Find Bugs",
    "Learn Concepts",
    "Practice Problems",
    "Learning History",
    "Improve Code",
    "Generate Test Cases",
]

PAGE_META: dict[str, dict[str, str]] = {
    "Home": {
        "icon": "🏠",
        "short": "Home",
        "subtitle": "Your Python learning dashboard and quick-launch hub",
        "instruction": "Choose one of the four core AI features below or review your Learning History.",
    },
    "Explain Code": {
        "icon": "📘",
        "short": "Explain Code",
        "subtitle": "Understand Python code step by step with beginner-friendly clarity",
        "instruction": "Paste Python code (or load a sample), select your level, and click Explain Code.",
    },
    "Find Bugs": {
        "icon": "🛠️",
        "short": "Find Bugs",
        "subtitle": "Spot syntax, logical, and runtime bugs with clear fixes",
        "instruction": "Paste your Python snippet (and optional traceback), then click Find Bugs.",
    },
    "Learn Concepts": {
        "icon": "📚",
        "short": "Learn Concepts",
        "subtitle": "Master Python topics with clear definitions, examples, and practice",
        "instruction": "Enter any Python topic, choose a difficulty level, and click Generate Explanation.",
    },
    "Practice Problems": {
        "icon": "🧠",
        "short": "Practice Problems",
        "subtitle": "50-question Python interview preparation with AI grading, hints, and scoring",
        "instruction": "Select a topic and difficulty, generate 50 questions, submit answers, and track your score.",
    },
    "Learning History": {
        "icon": "🗂️",
        "short": "Learning History",
        "subtitle": "Review your recent AI explanations, bug checks, lessons, and quiz scores",
        "instruction": "Filter or search your active session activities below, or expand any entry for full details.",
    },
    "Improve Code": {
        "icon": "✨",
        "short": "Improve Code",
        "subtitle": "Review PEP 8 style, readability, performance, and edge-case safety",
        "instruction": "Paste working Python code, choose focus areas, and click Suggest Improvements.",
    },
    "Generate Test Cases": {
        "icon": "🧪",
        "short": "Test Cases",
        "subtitle": "Design normal, edge, and boundary test suites for Python functions",
        "instruction": "Paste a Python function, pick a test style, and click Generate Test Cases.",
    },
}

SAMPLE_EXPLAIN_SNIPPETS: dict[str, str] = {
    "Factorial Loop": (
        "def factorial(n):\n"
        "    result = 1\n"
        "    for i in range(1, n + 1):\n"
        "        result *= i\n"
        "    return result\n\n"
        "print(factorial(5))"
    ),
    "Filter Even Numbers": (
        "numbers = [12, 7, 19, 4, 8, 15]\n"
        "evens = [num for num in numbers if num % 2 == 0]\n"
        "print(f'Even count: {len(evens)}')"
    ),
}

SAMPLE_ERROR_SNIPPETS: dict[str, tuple[str, str]] = {
    "Missing Colon (Syntax)": (
        "def greet(name)\n"
        "    print('Hello', name)\n\n"
        "greet('Ada')",
        "SyntaxError: expected ':'",
    ),
    "List Index Out of Range": (
        "scores = [85, 90, 78]\n"
        "for i in range(4):\n"
        "    print(scores[i])",
        "IndexError: list index out of range",
    ),
    "Division by Zero": (
        "total = 100\n"
        "count = 0\n"
        "average = total / count\n"
        "print(average)",
        "ZeroDivisionError: division by zero",
    ),
}

SAMPLE_IMPROVE_SNIPPETS: dict[str, str] = {
    "Manual Sum Loop": (
        "def f(x):\n"
        "    s = 0\n"
        "    for i in range(len(x)):\n"
        "        if x[i] > 0:\n"
        "            s = s + x[i]\n"
        "    return s"
    ),
    "Nested Conditionals": (
        "def check_grade(score):\n"
        "    if score >= 90:\n"
        "        return 'A'\n"
        "    else:\n"
        "        if score >= 80:\n"
        "            return 'B'\n"
        "        else:\n"
        "            return 'C or below'"
    ),
}

SAMPLE_TEST_SNIPPETS: dict[str, str] = {
    "Palindrome Checker": (
        "def is_palindrome(text):\n"
        "    cleaned = text.strip().lower()\n"
        "    return cleaned == cleaned[::-1]"
    ),
    "Average Calculator": (
        "def calculate_average(numbers):\n"
        "    if not numbers:\n"
        "        raise ValueError('List cannot be empty')\n"
        "    return sum(numbers) / len(numbers)"
    ),
}

PRACTICE_TOPIC_CATALOG: dict[str, list[str]] = {
    "Python Fundamentals": [
        "Variables",
        "Data Types",
        "Operators",
        "Type Conversion",
        "Input and Output",
        "Conditional Statements",
        "Loops",
    ],
    "Python Data Structures": [
        "Lists",
        "Tuples",
        "Sets",
        "Dictionaries",
        "Strings",
        "Nested Data Structures",
    ],
    "Functions": [
        "Function Arguments",
        "Return Values",
        "Lambda Functions",
        "Recursion",
        "Scope",
        "*args and **kwargs",
        "Higher-Order Functions",
    ],
    "Object-Oriented Programming": [
        "Classes and Objects",
        "Constructors",
        "Inheritance",
        "Polymorphism",
        "Encapsulation",
        "Abstraction",
        "Method Overriding",
        "Class Methods",
        "Static Methods",
        "Magic Methods",
    ],
    "Advanced Python": [
        "Iterators",
        "Generators",
        "Decorators",
        "Closures",
        "Context Managers",
        "Exception Handling",
        "File Handling",
        "Modules and Packages",
        "Regular Expressions",
        "Type Hints",
    ],
    "Python Data Structures and Algorithms": [
        "Arrays and Lists",
        "Searching",
        "Sorting",
        "Stack",
        "Queue",
        "Linked Lists",
        "Trees",
        "Graphs",
        "Hashing",
        "Recursion and Backtracking",
        "Dynamic Programming",
        "Time and Space Complexity",
    ],
    "Python Internals and Practical Programming": [
        "Memory Management",
        "Garbage Collection",
        "Shallow Copy and Deep Copy",
        "Mutable and Immutable Objects",
        "GIL",
        "Multithreading",
        "Multiprocessing",
        "Asynchronous Programming",
        "Python Standard Library",
        "Testing and Debugging",
        "Performance Optimization",
        "Packaging and Virtual Environments",
    ],
}


# ---------------------------------------------------------------------------
# 3D Motion CSS & Ambient Scene
# ---------------------------------------------------------------------------
def inject_custom_css() -> None:
    """Apply dark obsidian/navy 3D glassmorphic styling, animations, and depth."""
    st.markdown(
        """
        <style>
        /* Base dark volumetric atmosphere */
        .stApp {
            background:
                radial-gradient(ellipse 65% 42% at 50% -6%, rgba(139, 92, 246, 0.28), transparent 68%),
                radial-gradient(ellipse 45% 32% at 72% 14%, rgba(56, 189, 248, 0.10), transparent 62%),
                radial-gradient(ellipse 50% 40% at 15% 85%, rgba(124, 58, 237, 0.10), transparent 65%),
                #060A14;
            color: #E2E8F0;
            overflow-x: hidden;
        }

        /* Ambient 3D floating backdrop */
        .scene-3d-bg {
            position: fixed;
            inset: 0;
            pointer-events: none;
            overflow: hidden;
            z-index: 0;
        }
        .spotlight-beam {
            position: absolute;
            top: -18vh;
            left: 50%;
            width: 72vw;
            height: 70vh;
            transform: translateX(-50%);
            background: radial-gradient(ellipse at top, rgba(167, 139, 250, 0.20) 0%, rgba(139, 92, 246, 0.06) 45%, transparent 74%);
            filter: blur(22px);
            animation: spotlightPulse 7s ease-in-out infinite alternate;
        }
        .perspective-grid {
            position: absolute;
            left: -20%;
            right: -20%;
            bottom: -18vh;
            height: 55vh;
            background-image:
                linear-gradient(to right, rgba(139, 92, 246, 0.08) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(139, 92, 246, 0.08) 1px, transparent 1px);
            background-size: 64px 64px;
            transform: perspective(650px) rotateX(68deg);
            transform-origin: center bottom;
            mask-image: linear-gradient(to top, rgba(0, 0, 0, 0.55), transparent 85%);
            animation: gridScroll 18s linear infinite;
        }

        /* Floating 3D Python tokens */
        .float-token {
            position: absolute;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-weight: 700;
            color: rgba(196, 181, 253, 0.24);
            background: rgba(17, 26, 46, 0.35);
            border: 1px solid rgba(167, 139, 250, 0.16);
            border-radius: 14px;
            padding: 0.45rem 0.85rem;
            backdrop-filter: blur(4px);
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
            animation: float3d 12s ease-in-out infinite;
        }
        .tok-1 { top: 18%; left: 7%; font-size: 1.05rem; animation-duration: 11s; transform: rotate(-12deg); }
        .tok-2 { top: 32%; left: 12%; font-size: 1.3rem; color: rgba(167, 139, 250, 0.20); animation-duration: 14s; animation-delay: -3s; }
        .tok-3 { top: 64%; left: 6%; font-size: 1.15rem; animation-duration: 13s; animation-delay: -6s; }
        .tok-4 { top: 20%; right: 8%; font-size: 1.15rem; animation-duration: 12.5s; animation-delay: -2s; }
        .tok-5 { top: 44%; right: 6%; font-size: 1.35rem; color: rgba(196, 181, 253, 0.22); animation-duration: 15s; animation-delay: -5s; }
        .tok-6 { top: 72%; right: 10%; font-size: 1.0rem; animation-duration: 10.5s; animation-delay: -4s; }
        .tok-7 { top: 78%; left: 26%; font-size: 0.95rem; opacity: 0.7; animation-duration: 16s; animation-delay: -7s; }
        .tok-8 { top: 14%; left: 32%; font-size: 0.9rem; opacity: 0.6; animation-duration: 13.5s; animation-delay: -1s; }

        /* Floating glowing sparkles */
        .spark {
            position: absolute;
            width: 5px;
            height: 5px;
            border-radius: 50%;
            background: #C4B5FD;
            box-shadow: 0 0 12px #A78BFA, 0 0 22px rgba(139, 92, 246, 0.7);
            animation: riseSpark 9s linear infinite;
        }
        .sp-1 { left: 24%; bottom: 10%; animation-duration: 8s; }
        .sp-2 { left: 38%; bottom: 5%; animation-duration: 11s; animation-delay: -2s; }
        .sp-3 { left: 52%; bottom: 12%; animation-duration: 9.5s; animation-delay: -4s; }
        .sp-4 { left: 63%; bottom: 8%; animation-duration: 10.5s; animation-delay: -1s; }
        .sp-5 { left: 74%; bottom: 15%; animation-duration: 12s; animation-delay: -5s; }
        .sp-6 { left: 46%; bottom: 20%; animation-duration: 7.5s; animation-delay: -3s; }

        @keyframes spotlightPulse {
            0% { opacity: 0.75; transform: translateX(-50%) scale(0.97); }
            100% { opacity: 1; transform: translateX(-50%) scale(1.06); }
        }
        @keyframes gridScroll {
            0% { background-position: 0 0; }
            100% { background-position: 0 64px; }
        }
        @keyframes float3d {
            0%, 100% {
                transform: perspective(600px) translate3d(0, 0px, 0) rotateX(8deg) rotateY(-10deg) rotateZ(-4deg);
            }
            50% {
                transform: perspective(600px) translate3d(8px, -18px, 24px) rotateX(-8deg) rotateY(12deg) rotateZ(5deg);
            }
        }
        @keyframes riseSpark {
            0% { transform: translateY(0) scale(0.6); opacity: 0; }
            25% { opacity: 0.9; }
            80% { opacity: 0.55; }
            100% { transform: translateY(-65vh) scale(1.2); opacity: 0; }
        }
        @keyframes heroShimmer {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }

        /* Ensure main app content sits cleanly above ambient background */
        .main .block-container {
            position: relative;
            z-index: 2;
            padding-top: 1.15rem;
            padding-bottom: 3rem;
            max-width: 1220px;
        }

        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(10, 16, 32, 0.96) 0%, rgba(7, 11, 22, 0.98) 100%);
            border-right: 1px solid rgba(139, 92, 246, 0.22);
            backdrop-filter: blur(14px);
        }

        /* Glassmorphic top bar wrapper */
        .top-nav-shell {
            background: rgba(15, 23, 42, 0.65);
            border: 1px solid rgba(139, 92, 246, 0.28);
            border-radius: 999px;
            padding: 0.45rem 0.9rem;
            margin-bottom: 1.25rem;
            backdrop-filter: blur(16px);
            box-shadow: 0 12px 32px rgba(2, 6, 23, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.06);
        }
        .brand-logo {
            display: flex;
            align-items: center;
            gap: 0.55rem;
            font-weight: 800;
            font-size: 1.08rem;
            color: #F8FAFC;
            letter-spacing: -0.01em;
            padding-top: 0.28rem;
        }
        .brand-mark {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 30px;
            height: 30px;
            border-radius: 9px;
            background: linear-gradient(135deg, #8B5CF6, #6366F1);
            color: #FFFFFF;
            font-family: ui-monospace, monospace;
            font-size: 0.85rem;
            box-shadow: 0 0 18px rgba(139, 92, 246, 0.6);
        }

        /* Hero typography like sleek SaaS reference */
        .hero-stage {
            text-align: center;
            padding: 1.35rem 1rem 0.65rem 1rem;
            margin-bottom: 0.5rem;
        }
        .hero-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            background: rgba(15, 23, 42, 0.72);
            border: 1px solid rgba(167, 139, 250, 0.35);
            border-radius: 999px;
            padding: 0.3rem 0.95rem;
            color: #DDD6FE;
            font-size: 0.82rem;
            font-weight: 600;
            margin-bottom: 0.85rem;
            backdrop-filter: blur(10px);
        }
        .hero-eyebrow-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #A78BFA;
            box-shadow: 0 0 10px #A78BFA;
        }
        .hero-title {
            font-size: clamp(2.1rem, 4.4vw, 3.45rem);
            font-weight: 800;
            line-height: 1.08;
            letter-spacing: -0.03em;
            margin: 0 auto 0.75rem auto;
            max-width: 840px;
            color: #F8FAFC;
        }
        .hero-gradient-text {
            background: linear-gradient(90deg, #F8FAFC 0%, #C4B5FD 45%, #8B5CF6 80%, #E0E7FF 100%);
            background-size: 200% auto;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: heroShimmer 6s ease infinite;
        }
        .hero-sub {
            color: #94A3B8;
            font-size: 1.02rem;
            max-width: 680px;
            margin: 0 auto 1rem auto;
            line-height: 1.55;
        }
        .micro-badges {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 1.15rem;
            color: #CBD5E1;
            font-size: 0.84rem;
            margin-bottom: 1.15rem;
        }
        .micro-badge-item span {
            color: #A78BFA;
            font-weight: 700;
        }

        /* 3D Interactive Glass Cards */
        .mentor-card-3d {
            background: linear-gradient(145deg, rgba(19, 29, 53, 0.82) 0%, rgba(12, 19, 36, 0.88) 100%);
            border: 1px solid rgba(139, 92, 246, 0.26);
            border-radius: 16px;
            padding: 1.2rem 1.35rem;
            margin-bottom: 0.9rem;
            backdrop-filter: blur(14px);
            box-shadow: 0 14px 34px rgba(2, 6, 23, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.05);
            transform-style: preserve-3d;
            transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.28s ease, box-shadow 0.28s ease;
        }
        .mentor-card-3d:hover {
            transform: perspective(900px) rotateX(3.5deg) rotateY(-3.5deg) translateY(-6px) scale(1.012);
            border-color: rgba(167, 139, 250, 0.65);
            box-shadow: 0 22px 44px rgba(109, 40, 217, 0.24), 0 0 24px rgba(139, 92, 246, 0.16);
        }

        .metric-card-3d {
            background: linear-gradient(155deg, rgba(18, 28, 51, 0.85), rgba(11, 17, 32, 0.9));
            border: 1px solid rgba(139, 92, 246, 0.26);
            border-radius: 16px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.75rem;
            backdrop-filter: blur(12px);
            box-shadow: 0 12px 28px rgba(2, 6, 23, 0.5);
            transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
        }
        .metric-card-3d:hover {
            transform: perspective(800px) rotateX(4deg) rotateY(4deg) translateY(-4px);
            border-color: rgba(196, 181, 253, 0.55);
            box-shadow: 0 18px 36px rgba(139, 92, 246, 0.22);
        }
        .metric-label {
            color: #94A3B8;
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 0.3rem;
        }
        .metric-value {
            color: #F8FAFC;
            font-size: 1.48rem;
            font-weight: 800;
            line-height: 1.2;
        }
        .metric-sub {
            color: #A78BFA;
            font-size: 0.8rem;
            margin-top: 0.22rem;
        }

        .sample-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            background: rgba(139, 92, 246, 0.16);
            color: #DDD6FE;
            border: 1px solid rgba(167, 139, 250, 0.40);
            border-radius: 999px;
            padding: 0.22rem 0.75rem;
            font-size: 0.76rem;
            font-weight: 600;
            margin-bottom: 0.65rem;
        }
        .tag-pill {
            display: inline-block;
            background: rgba(99, 102, 241, 0.18);
            color: #E0E7FF;
            border: 1px solid rgba(139, 92, 246, 0.35);
            border-radius: 999px;
            padding: 0.2rem 0.7rem;
            font-size: 0.78rem;
            margin-right: 0.4rem;
            margin-bottom: 0.35rem;
            transition: transform 0.2s ease, background 0.2s ease;
        }
        .tag-pill:hover {
            transform: translateY(-2px);
            background: rgba(139, 92, 246, 0.32);
        }

        .line-row-3d {
            background: rgba(13, 21, 38, 0.85);
            border: 1px solid rgba(148, 163, 184, 0.16);
            border-left: 3px solid #8B5CF6;
            border-radius: 12px;
            padding: 0.7rem 0.95rem;
            margin-bottom: 0.55rem;
            transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
        }
        .line-row-3d:hover {
            transform: translateX(6px);
            border-color: rgba(167, 139, 250, 0.45);
            box-shadow: 0 8px 22px rgba(139, 92, 246, 0.14);
        }
        .line-row-active {
            background: linear-gradient(135deg, rgba(139, 92, 246, 0.22), rgba(15, 23, 42, 0.92));
            border: 1px solid rgba(196, 181, 253, 0.65);
            border-left: 4px solid #C4B5FD;
            box-shadow: 0 12px 28px rgba(139, 92, 246, 0.25);
        }
        .line-code {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            color: #C4B5FD;
            font-size: 0.88rem;
            white-space: pre-wrap;
            word-break: break-word;
        }
        .line-desc {
            color: #CBD5E1;
            font-size: 0.9rem;
            margin-top: 0.25rem;
        }

        /* Animated quality meter bars */
        .meter-track {
            width: 100%;
            height: 8px;
            background: rgba(148, 163, 184, 0.14);
            border-radius: 999px;
            overflow: hidden;
            margin-top: 0.35rem;
        }
        .meter-fill {
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #7C3AED, #A78BFA, #38BDF8);
            box-shadow: 0 0 12px rgba(139, 92, 246, 0.65);
        }

        /* Pill buttons & inputs */
        .stButton > button {
            border-radius: 999px;
            border: 1px solid rgba(139, 92, 246, 0.32);
            background: rgba(15, 23, 42, 0.72);
            color: #E2E8F0;
            font-weight: 600;
            backdrop-filter: blur(8px);
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
        }
        .stButton > button:hover {
            transform: translateY(-2px);
            border-color: rgba(196, 181, 253, 0.7);
            box-shadow: 0 8px 22px rgba(139, 92, 246, 0.28);
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #F8FAFC 0%, #DDD6FE 100%);
            border: 1px solid rgba(255, 255, 255, 0.75);
            color: #090D16;
            font-weight: 700;
            box-shadow: 0 8px 26px rgba(167, 139, 250, 0.42);
        }
        .stButton > button[kind="primary"]:hover {
            box-shadow: 0 12px 32px rgba(167, 139, 250, 0.65);
        }
        .stTextArea textarea, .stTextInput input {
            background-color: rgba(11, 18, 34, 0.88) !important;
            border-radius: 14px !important;
            border: 1px solid rgba(139, 92, 246, 0.30) !important;
            color: #E2E8F0 !important;
        }
        </style>

        <div class="scene-3d-bg" aria-hidden="true">
            <div class="spotlight-beam"></div>
            <div class="perspective-grid"></div>
            <div class="float-token tok-1">def solve(n):</div>
            <div class="float-token tok-2">for i in range(n):</div>
            <div class="float-token tok-3">[x**2 for x in a]</div>
            <div class="float-token tok-4">O(n log n)</div>
            <div class="float-token tok-5">try: ... except:</div>
            <div class="float-token tok-6">lambda k: k + 1</div>
            <div class="float-token tok-7">assert ok is True</div>
            <div class="float-token tok-8">{'ast': 'safe'}</div>
            <div class="spark sp-1"></div>
            <div class="spark sp-2"></div>
            <div class="spark sp-3"></div>
            <div class="spark sp-4"></div>
            <div class="spark sp-5"></div>
            <div class="spark sp-6"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_interactive_3d_stage() -> None:
    """Render an interactive mouse-reactive 3D Python knowledge constellation."""
    st.iframe(
        """
        <!DOCTYPE html>
        <html lang="en">
        <head>
        <meta charset="utf-8" />
        <style>
            * { box-sizing: border-box; margin: 0; padding: 0; }
            body {
                background: transparent;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                color: #E2E8F0;
                overflow: hidden;
            }
            .stage-wrap {
                position: relative;
                width: 100%;
                height: 300px;
                border-radius: 20px;
                background: radial-gradient(circle at 50% 45%, rgba(139, 92, 246, 0.20), rgba(9, 14, 28, 0.88) 72%);
                border: 1px solid rgba(167, 139, 250, 0.34);
                box-shadow: 0 20px 50px rgba(2, 6, 23, 0.65), inset 0 1px 0 rgba(255, 255, 255, 0.08);
                overflow: hidden;
                cursor: grab;
            }
            .stage-wrap:active { cursor: grabbing; }
            canvas {
                display: block;
                width: 100%;
                height: 100%;
            }
            .hud-top {
                position: absolute;
                top: 12px;
                left: 16px;
                right: 16px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                pointer-events: none;
                font-size: 12px;
            }
            .hud-pill {
                background: rgba(15, 23, 42, 0.72);
                border: 1px solid rgba(167, 139, 250, 0.35);
                color: #DDD6FE;
                padding: 5px 12px;
                border-radius: 999px;
                backdrop-filter: blur(8px);
            }
            .hud-bottom {
                position: absolute;
                bottom: 12px;
                left: 16px;
                right: 16px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 10px;
                pointer-events: none;
            }
            .tip-box {
                background: rgba(11, 17, 32, 0.84);
                border: 1px solid rgba(139, 92, 246, 0.42);
                border-radius: 12px;
                padding: 8px 14px;
                font-size: 12.5px;
                color: #F1F5F9;
                backdrop-filter: blur(10px);
                max-width: 78%;
            }
            .tip-title {
                color: #C4B5FD;
                font-weight: 700;
                margin-right: 6px;
            }
        </style>
        </head>
        <body>
            <div class="stage-wrap" id="stage">
                <canvas id="scene"></canvas>
                <div class="hud-top">
                    <span class="hud-pill">Interactive 3D Python Matrix</span>
                    <span class="hud-pill">Drag to Orbit · Click Any Node</span>
                </div>
                <div class="hud-bottom">
                    <div class="tip-box" id="tipBox">
                        <span class="tip-title">AST &amp; Functions:</span>
                        <span id="tipText">Move your cursor to steer the 3D space or click any floating Python node to inspect a quick tip.</span>
                    </div>
                </div>
            </div>
            <script>
                const canvas = document.getElementById("scene");
                const ctx = canvas.getContext("2d");
                const stage = document.getElementById("stage");
                const tipBox = document.getElementById("tipBox");

                let width = 0, height = 0, dpr = window.devicePixelRatio || 1;
                function resize() {
                    const rect = stage.getBoundingClientRect();
                    width = rect.width;
                    height = rect.height;
                    canvas.width = width * dpr;
                    canvas.height = height * dpr;
                    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
                }
                resize();
                window.addEventListener("resize", resize);

                const nodes = [
                    { label: "def()", tip: "Functions keep logic modular, reusable, and easy to unit test.", x: 1.15, y: 0.35, z: 0.45 },
                    { label: "for / in", tip: "Iterate directly over sequence items rather than manual index counters.", x: -1.10, y: 0.50, z: 0.30 },
                    { label: "try / except", tip: "Handle predictable edge cases gracefully instead of crashing.", x: 0.25, y: -1.05, z: 0.65 },
                    { label: "PEP 8", tip: "Clear snake_case names and short functions make code self-documenting.", x: -0.55, y: -0.85, z: -0.75 },
                    { label: "pytest", tip: "Write normal, edge, and boundary test cases before refactoring.", x: 0.95, y: -0.45, z: -0.70 },
                    { label: "[x for x]", tip: "List comprehensions express map/filter transforms cleanly in one line.", x: -1.05, y: -0.25, z: -0.55 },
                    { label: "O(n)", tip: "Single-pass loops and hash lookups scale cleanly on large inputs.", x: 0.10, y: 1.10, z: -0.50 },
                    { label: "dict{}", tip: "Dictionaries give O(1) average lookup for counts, caches, and grouping.", x: 0.55, y: 0.80, z: 0.78 }
                ];

                const edges = [
                    [0, 1], [0, 4], [0, 7], [1, 5], [1, 6],
                    [2, 3], [2, 4], [3, 5], [6, 7], [4, 7], [2, 0]
                ];

                const dust = Array.from({ length: 68 }, () => ({
                    x: (Math.random() - 0.5) * 3.4,
                    y: (Math.random() - 0.5) * 2.2,
                    z: (Math.random() - 0.5) * 2.6,
                    r: 1.1 + Math.random() * 1.9
                }));

                let rotY = 0.2, rotX = 0.15, targetMX = 0, targetMY = 0;
                let dragging = false, lastX = 0, lastY = 0;
                let mouseX = -999, mouseY = -999;
                let projectedNodes = [];

                stage.addEventListener("pointerdown", (e) => {
                    dragging = true;
                    lastX = e.clientX;
                    lastY = e.clientY;
                });
                window.addEventListener("pointerup", () => { dragging = false; });
                window.addEventListener("pointermove", (e) => {
                    const rect = stage.getBoundingClientRect();
                    mouseX = e.clientX - rect.left;
                    mouseY = e.clientY - rect.top;
                    if (dragging) {
                        rotY += (e.clientX - lastX) * 0.008;
                        rotX += (e.clientY - lastY) * 0.008;
                        lastX = e.clientX;
                        lastY = e.clientY;
                    } else if (mouseX >= 0 && mouseX <= width && mouseY >= 0 && mouseY <= height) {
                        targetMX = ((mouseX / width) - 0.5) * 0.55;
                        targetMY = ((mouseY / height) - 0.5) * 0.45;
                    }
                });

                stage.addEventListener("click", (e) => {
                    const rect = stage.getBoundingClientRect();
                    const cx = e.clientX - rect.left;
                    const cy = e.clientY - rect.top;
                    let closest = null, bestDist = 42;
                    for (const p of projectedNodes) {
                        const d = Math.hypot(p.sx - cx, p.sy - cy);
                        if (d < bestDist) {
                            bestDist = d;
                            closest = p.node;
                        }
                    }
                    if (closest) {
                        tipBox.innerHTML = `<span class="tip-title">${closest.label}:</span><span>${closest.tip}</span>`;
                    }
                });

                function project(x, y, z, ay, ax) {
                    const cy = Math.cos(ay), sy = Math.sin(ay);
                    const x1 = x * cy - z * sy;
                    const z1 = x * sy + z * cy;
                    const cx = Math.cos(ax), sx = Math.sin(ax);
                    const y2 = y * cx - z1 * sx;
                    const z2 = y * sx + z1 * cx;
                    const fov = 320;
                    const dist = 3.4;
                    const scale = fov / (dist + z2);
                    return {
                        sx: width * 0.5 + x1 * scale * 1.35,
                        sy: height * 0.48 + y2 * scale * 1.15,
                        scale,
                        z: z2
                    };
                }

                function tick() {
                    ctx.clearRect(0, 0, width, height);
                    if (!dragging) {
                        rotY += 0.0042;
                    }
                    const ay = rotY + targetMX;
                    const ax = rotX + targetMY;

                    // Draw 3D dust particles
                    for (const p of dust) {
                        const pr = project(p.x, p.y, p.z, ay * 0.7, ax * 0.7);
                        const alpha = Math.max(0.12, Math.min(0.85, (1.8 - pr.z) * 0.35));
                        ctx.beginPath();
                        ctx.arc(pr.sx, pr.sy, p.r * (pr.scale / 110), 0, Math.PI * 2);
                        ctx.fillStyle = `rgba(196, 181, 253, ${alpha})`;
                        ctx.fill();
                    }

                    // Project nodes
                    projectedNodes = nodes.map((node, idx) => ({
                        idx,
                        node,
                        ...project(node.x, node.y, node.z, ay, ax)
                    }));

                    // Draw 3D edges
                    for (const [a, b] of edges) {
                        const pa = projectedNodes[a];
                        const pb = projectedNodes[b];
                        const grad = ctx.createLinearGradient(pa.sx, pa.sy, pb.sx, pb.sy);
                        grad.addColorStop(0, "rgba(139, 92, 246, 0.38)");
                        grad.addColorStop(1, "rgba(56, 189, 248, 0.25)");
                        ctx.beginPath();
                        ctx.moveTo(pa.sx, pa.sy);
                        ctx.lineTo(pb.sx, pb.sy);
                        ctx.strokeStyle = grad;
                        ctx.lineWidth = 1.35;
                        ctx.stroke();
                    }

                    // Depth sort nodes back-to-front
                    const sorted = [...projectedNodes].sort((u, v) => v.z - u.z);
                    for (const p of sorted) {
                        const hovered = Math.hypot(p.sx - mouseX, p.sy - mouseY) < 34;
                        const pillW = Math.max(66, p.node.label.length * 9 + 24);
                        const pillH = 28;
                        const x0 = p.sx - pillW / 2;
                        const y0 = p.sy - pillH / 2;

                        ctx.save();
                        ctx.beginPath();
                        ctx.roundRect(x0, y0, pillW, pillH, 14);
                        ctx.fillStyle = hovered ? "rgba(124, 58, 237, 0.85)" : "rgba(15, 23, 42, 0.86)";
                        ctx.fill();
                        ctx.lineWidth = hovered ? 1.8 : 1.1;
                        ctx.strokeStyle = hovered ? "#F8FAFC" : "rgba(167, 139, 250, 0.55)";
                        ctx.shadowColor = "rgba(139, 92, 246, 0.65)";
                        ctx.shadowBlur = hovered ? 18 : 8;
                        ctx.stroke();

                        ctx.fillStyle = hovered ? "#FFFFFF" : "#E2E8F0";
                        ctx.font = "600 12px ui-monospace, SFMono-Regular, Menlo, monospace";
                        ctx.textAlign = "center";
                        ctx.textBaseline = "middle";
                        ctx.fillText(p.node.label, p.sx, p.sy + 0.5);
                        ctx.restore();
                    }
                    requestAnimationFrame(tick);
                }
                tick();
            </script>
        </body>
        </html>
        """,
        height=312,
    )


def render_top_navbar(current_page: str) -> None:
    """Render a clean, balanced top glassmorphic pill navigation bar."""
    st.markdown('<div class="top-nav-shell">', unsafe_allow_html=True)
    cols = st.columns([1.75, 0.85, 1.15, 1.05, 1.25, 1.4, 1.4, 1.25], gap="small")

    with cols[0]:
        st.markdown(
            """
            <div class="brand-logo">
                <span class="brand-mark">&lt;/&gt;</span>
                <span>AI Code Mentor</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    for idx, page in enumerate(PRIMARY_PAGES):
        with cols[idx + 1]:
            is_active = page == current_page
            st.button(
                PAGE_META[page]["short"],
                key=f"top_nav_{page}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
                on_click=navigate_to,
                args=(page,),
            )

    with cols[-1]:
        st.button(
            "Start Learning →",
            key="top_nav_cta",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("Explain Code",),
        )
    st.markdown("</div>", unsafe_allow_html=True)


def render_page_header(page_name: str) -> None:
    """Render a clean 3D glass page header with title, description, and instructions."""
    meta = PAGE_META[page_name]
    st.markdown(
        f"""
        <div class="mentor-card-3d" style="padding: 1.05rem 1.4rem; margin-bottom: 1.15rem;">
            <h2 style="margin: 0 0 0.22rem 0; color: #F8FAFC;">
                {html.escape(meta['icon'])} {html.escape(page_name)}
            </h2>
            <p style="margin: 0 0 0.35rem 0; color: #CBD5E1; font-size: 0.96rem;">
                {html.escape(meta['subtitle'])}
            </p>
            <p style="margin: 0; color: #A78BFA; font-size: 0.85rem;">
                <strong>How to use:</strong> {html.escape(meta['instruction'])}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sample_output_pill(label: str = "Sample Output Preview") -> None:
    """Display a subtle, clear pill indicating sample output."""
    st.markdown(
        f'<span class="sample-pill">✨ {html.escape(label)}</span>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Session State & Navigation Helpers
# ---------------------------------------------------------------------------
def init_session_state() -> None:
    """Initialize all required session state keys safely."""
    defaults: dict[str, Any] = {
        "nav_radio": "Home",
        "history": [],
        "history_dedup_keys": set(),
        "confirm_clear_history": False,
        "results": {},
        "explain_code_input": SAMPLE_EXPLAIN_SNIPPETS["Factorial Loop"],
        "errors_code_input": SAMPLE_ERROR_SNIPPETS["Missing Colon (Syntax)"][0],
        "errors_trace_input": SAMPLE_ERROR_SNIPPETS["Missing Colon (Syntax)"][1],
        "concepts_topic_input": "For Loops",
        "improve_code_input": SAMPLE_IMPROVE_SNIPPETS["Manual Sum Loop"],
        "tests_code_input": SAMPLE_TEST_SNIPPETS["Palindrome Checker"],
        "practice": {
            "session_uid": datetime.now().strftime("%Y%m%d%H%M%S%f"),
            "topic": "",
            "difficulty": "Beginner",
            "questions": [],
            "batches_loaded": 0,
            "current_index": 0,
            "answers": {},
            "evaluations": {},
            "hints": {},
            "skipped": [],
            "show_report": False,
        },
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def navigate_to(page_name: str) -> None:
    """Callback to switch the active page cleanly."""
    if page_name in PAGES:
        st.session_state.nav_radio = page_name


def set_state_value(key: str, value: Any) -> None:
    """Callback helper to populate an input widget key."""
    st.session_state[key] = value


def load_error_sample(code_val: str, trace_val: str) -> None:
    """Callback to populate both code and traceback inputs on Find Bugs."""
    st.session_state.errors_code_input = code_val
    st.session_state.errors_trace_input = trace_val


def _sanitize_history_text(text: str) -> str:
    """Redact potential API key values before storing anything in session history."""
    cleaned = text.strip()
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if env_key and env_key != "YOUR_API_KEY_HERE" and env_key in cleaned:
        cleaned = cleaned.replace(env_key, "[REDACTED]")
    cleaned = re.sub(r"AIza[0-9A-Za-z\-_]{20,}", "[REDACTED]", cleaned)
    return cleaned


def record_history(
    feature: str,
    difficulty: str,
    user_input: str,
    summary: str,
    ai_response: str = "",
    dedup_id: str | None = None,
) -> None:
    """Append a deduplicated learning activity to in-memory session history."""
    safe_input = _sanitize_history_text(user_input)
    safe_response = _sanitize_history_text(ai_response)
    safe_summary = _sanitize_history_text(summary)

    sig_source = f"{feature}|{difficulty}|{safe_input}|{safe_response}|{dedup_id or ''}"
    sig = hashlib.sha256(sig_source.encode("utf-8")).hexdigest()
    dedup_keys: set[str] = st.session_state.setdefault("history_dedup_keys", set())
    if sig in dedup_keys:
        return
    dedup_keys.add(sig)

    cleaned_preview = " ".join(safe_input.splitlines())
    if len(cleaned_preview) > 120:
        cleaned_preview = cleaned_preview[:117] + "..."

    entry = {
        "id": len(st.session_state.history) + 1,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "feature": feature,
        "difficulty": difficulty,
        "user_input": safe_input or "(No input)",
        "input_preview": cleaned_preview or "(No input)",
        "ai_response": safe_response or safe_summary,
        "summary": safe_summary,
    }
    st.session_state.history.insert(0, entry)


def _normalize_ai_markdown(text: str) -> str:
    """Clean up minor formatting artifacts and handle incomplete AI text gracefully."""
    cleaned = (text or "").strip()
    if not cleaned:
        return "The AI returned an empty response. Please try again."
    if cleaned.count("```") % 2 == 1:
        cleaned += "\n```"
    return cleaned


# ---------------------------------------------------------------------------
# Safe Static Validation & Sample Analyzers (Never Execute User Code)
# ---------------------------------------------------------------------------
def validate_code_input(code: str, field_label: str = "Python code") -> tuple[bool, str]:
    """Validate non-empty text and safe character limits."""
    stripped = code.strip()
    if not stripped:
        return False, f"Please enter {field_label} before running this action."
    if len(stripped) < 3:
        return False, f"{field_label.capitalize()} is too short. Please provide a meaningful snippet."
    if len(code) > MAX_CODE_CHARS:
        return (
            False,
            f"{field_label.capitalize()} exceeds the {MAX_CODE_CHARS:,}-character limit.",
        )
    return True, ""


def safe_parse_python(code: str) -> tuple[ast.Module | None, SyntaxError | None]:
    """Parse Python syntax using AST only; never compiles or executes user code."""
    try:
        tree = ast.parse(code)
        return tree, None
    except SyntaxError as exc:
        return None, exc


def describe_python_line(line: str, difficulty: str) -> str:
    """Produce a safe, rule-based explanation for a single Python line."""
    stripped = line.strip()
    if not stripped:
        return "Blank line used to separate logical sections for readability."
    if stripped.startswith("#"):
        return "Comment ignored by Python; documents intent for human readers."
    if stripped.startswith(("import ", "from ")):
        return "Imports external or standard-library functionality into this module."
    if stripped.startswith("def "):
        return (
            "Defines a reusable function block with parameters."
            if difficulty == "Beginner"
            else "Binds a new function object and signature in the current namespace."
        )
    if stripped.startswith("class "):
        return "Declares a class blueprint encapsulating attributes and methods."
    if stripped.startswith("for "):
        return "Starts a definite loop iterating over each item in a sequence or iterable."
    if stripped.startswith("while "):
        return "Starts a conditional loop that repeats while its condition remains truthy."
    if stripped.startswith(("if ", "elif ", "else:")):
        return "Controls branching flow based on conditional evaluation."
    if stripped.startswith("return"):
        return "Exits the current function and sends the resulting value back to the caller."
    if stripped.startswith("print("):
        return "Outputs formatted text or values to standard output (console)."
    if stripped.startswith("raise "):
        return "Explicitly raises an exception when an invalid state or input occurs."
    if "=" in stripped and not stripped.startswith(("==", "!=")) and "==" not in stripped:
        return (
            "Assigns a computed value or expression to a variable."
            if difficulty == "Beginner"
            else "Evaluates the right-hand expression and binds its reference to the target name."
        )
    return "Evaluates a Python expression or statement in sequence."


def extract_concepts(code: str) -> list[str]:
    """Detect common Python constructs statically for concept tags."""
    concepts: list[str] = []
    checks = [
        ("def ", "Functions"),
        ("for ", "For Loops"),
        ("while ", "While Loops"),
        ("if ", "Conditionals"),
        ("return", "Return Values"),
        ("[", "Lists / Indexing"),
        ("class ", "Classes / OOP"),
        ("try:", "Exception Handling"),
        ("import ", "Modules"),
        ("f'", "F-Strings"),
        ('f"', "F-Strings"),
    ]
    for token, label in checks:
        if token in code and label not in concepts:
            concepts.append(label)
    return concepts or ["Basic Statements"]


def build_demo_explanation(code: str, difficulty: str, mode: str) -> dict[str, Any]:
    """Build structured sample code explanation data."""
    tree, syntax_err = safe_parse_python(code)
    lines = code.splitlines()
    non_empty_count = sum(1 for ln in lines if ln.strip())
    concepts = extract_concepts(code)

    tone_prefix = {
        "Beginner": "Plain-English Overview",
        "Intermediate": "Structured Walkthrough",
        "Advanced": "Technical Summary",
    }[difficulty]

    summary = (
        f"{tone_prefix} ({difficulty} Level): This snippet spans {len(lines)} line(s) "
        f"({non_empty_count} non-empty) and demonstrates {', '.join(concepts[:4])}. "
    )
    if tree is not None:
        fn_count = sum(isinstance(n, ast.FunctionDef) for n in ast.walk(tree))
        loop_count = sum(isinstance(n, (ast.For, ast.While)) for n in ast.walk(tree))
        summary += f"Static AST inspection found {fn_count} function definition(s) and {loop_count} loop(s)."
    else:
        summary += (
            f"Static syntax parser noticed an issue near line {syntax_err.lineno or 1} "
            f"({syntax_err.msg}). Check Find Errors for step-by-step debugging."
        )

    line_items = [
        {
            "line_no": idx,
            "code": ln if ln.strip() else "(blank line)",
            "explanation": describe_python_line(ln, difficulty),
        }
        for idx, ln in enumerate(lines, start=1)
    ]

    return {
        "summary": summary,
        "concepts": concepts,
        "line_items": line_items,
        "mode": mode,
        "syntax_warning": (
            f"Syntax notice on line {syntax_err.lineno}: {syntax_err.msg}"
            if syntax_err
            else ""
        ),
    }


def build_demo_error_analysis(code: str, traceback_text: str, difficulty: str) -> dict[str, Any]:
    """Build safe static + sample error analysis without executing code."""
    _, syntax_err = safe_parse_python(code) if code.strip() else (None, None)
    combined = f"{traceback_text}\n{code}".lower()

    if syntax_err is not None:
        err_type = type(syntax_err).__name__
        location = f"Line {syntax_err.lineno or 1}, column {syntax_err.offset or 1}"
        why = (
            f"Python could not parse your code because of `{syntax_err.msg}`. "
            "Syntax and indentation errors prevent the program from starting."
        )
        fix_hint = (
            "Check for missing colons (`:`) after `def`, `if`, `for`, or `while`, "
            "unclosed parentheses/quotes, or inconsistent indentation."
        )
        sample_fix = (
            "def greet(name):  # Ensure trailing colon ':'\n"
            "    print('Hello', name)"
        )
    elif "zerodivisionerror" in combined or "/ 0" in combined or "/ count" in combined:
        err_type = "ZeroDivisionError"
        location = "Division expression where the denominator evaluates to 0"
        why = "Dividing any number by zero is undefined in Python and raises `ZeroDivisionError`."
        fix_hint = "Guard the division with `if denominator == 0:` before dividing."
        sample_fix = (
            "if count == 0:\n"
            "    average = 0\n"
            "else:\n"
            "    average = total / count"
        )
    elif "indexerror" in combined:
        err_type = "IndexError"
        location = "Sequence indexing (`list[i]`)"
        why = "Your code accessed an index outside the valid range `0 .. len(seq) - 1`."
        fix_hint = "Iterate directly over items (`for item in items:`) or limit `range(len(items))`."
        sample_fix = "for score in scores:\n    print(score)"
    elif "typeerror" in combined:
        err_type = "TypeError"
        location = "Operation or function call with incompatible types"
        why = "An operation (such as combining a string and an integer) received an unexpected data type."
        fix_hint = "Verify variable types or convert values explicitly using `int()`, `str()`, or `float()`."
        sample_fix = "message = 'Score: ' + str(95)"
    elif "nameerror" in combined:
        err_type = "NameError"
        location = "Variable or function reference"
        why = "Python encountered a name not yet defined in the current scope (often a spelling typo)."
        fix_hint = "Check spelling, capitalization, and ensure the variable is assigned before it is used."
        sample_fix = "user_name = 'Ada'\nprint(user_name)"
    else:
        err_type = "Logical / Runtime Review"
        location = "General code flow"
        why = (
            "No syntax errors were found by static parsing. If output differs from expectations, "
            "inspect loop boundaries, variable updates, and return statements."
        )
        fix_hint = "Trace intermediate values or paste the exact traceback for targeted diagnostics."
        sample_fix = "if not data:\n    print('Input is empty')"

    depth_note = {
        "Beginner": "Tip: Read the final line of a Python traceback first — it names the exact error type.",
        "Intermediate": "Tip: Isolate the failing line and verify assumptions on edge inputs.",
        "Advanced": "Tip: Add type hints and defensive assertions to catch contract violations early.",
    }[difficulty]

    return {
        "error_type": err_type,
        "location": location,
        "why": why,
        "fix_hint": fix_hint,
        "sample_fix": sample_fix,
        "depth_note": depth_note,
    }


def build_demo_improvements(code: str, focus_areas: list[str], difficulty: str) -> dict[str, Any]:
    """Build structured sample improvement suggestions and quality scores."""
    suggestions: list[dict[str, str]] = []
    if "Readability & PEP 8" in focus_areas:
        suggestions.append(
            {
                "category": "Readability & PEP 8",
                "finding": "Use descriptive variable and function names instead of single-letter identifiers.",
                "action": "Rename functions as clear verbs (`sum_positive_numbers`) and include a concise docstring.",
            }
        )
    if "Performance" in focus_areas:
        suggestions.append(
            {
                "category": "Performance",
                "finding": "Avoid `range(len(seq))` indexing loops when direct iteration or built-ins work.",
                "action": "Use built-in `sum()` with a generator expression (`sum(n for n in numbers if n > 0)`).",
            }
        )
    if "Pythonic Idioms" in focus_areas:
        suggestions.append(
            {
                "category": "Pythonic Idioms",
                "finding": "Deeply nested `if/else` blocks can be flattened using `elif` and early returns.",
                "action": "Prefer guard clauses at the top of functions to reduce indentation depth.",
            }
        )
    if "Edge-Case Safety" in focus_areas:
        suggestions.append(
            {
                "category": "Edge-Case Safety",
                "finding": "Functions handling collections should guard against empty lists or `None` inputs.",
                "action": "Check `if not items:` or validate types before processing.",
            }
        )

    if difficulty == "Beginner":
        refactored_code = (
            "def sum_positive_numbers(numbers):\n"
            '    """Add up all numbers greater than zero."""\n'
            "    total = 0\n"
            "    for number in numbers:\n"
            "        if number > 0:\n"
            "            total += number\n"
            "    return total"
        )
    else:
        refactored_code = (
            "def sum_positive_numbers(numbers: list[float]) -> float:\n"
            '    """Return the total of all positive values in numbers."""\n'
            "    if not numbers:\n"
            "        return 0.0\n"
            "    return sum(value for value in numbers if value > 0)"
        )

    line_count = max(1, len(code.splitlines()))
    readability_score = max(62, min(94, 88 - (line_count // 3)))
    safety_score = 86 if "if " in code else 68

    return {
        "suggestions": suggestions,
        "refactored_code": refactored_code,
        "scores": {
            "Readability": readability_score,
            "Pythonic Style": 78 if "for " in code else 84,
            "Edge-Case Safety": safety_score,
        },
        "summary": f"Generated {len(suggestions)} improvement recommendation(s) for {difficulty} level.",
    }


ALL_TOPICS_BATCH_PLAN: dict[int, str] = {
    1: "Python Fundamentals (Variables, Data Types, Operators, Type Conversion, I/O, Conditionals, Loops) and Python Data Structures (Lists, Tuples, Sets, Dictionaries, Strings, Nested Structures)",
    2: "Functions (Arguments, Return Values, Lambda, Recursion, Scope, *args/**kwargs, Higher-Order Functions) and Object-Oriented Programming (Classes, Constructors, Inheritance, Polymorphism, Encapsulation, Abstraction, Overriding, Class/Static/Magic Methods)",
    3: "Advanced Python (Iterators, Generators, Decorators, Closures, Context Managers, Exception Handling, File Handling, Modules/Packages, Regex, Type Hints)",
    4: "Python Data Structures and Algorithms (Arrays/Lists, Searching, Sorting, Stack, Queue, Linked Lists, Trees, Graphs, Hashing, Recursion/Backtracking, Dynamic Programming, Time/Space Complexity)",
    5: "Python Internals and Practical Programming (Memory Management, Garbage Collection, Shallow/Deep Copy, Mutable vs Immutable, GIL, Multithreading, Multiprocessing, Async, Standard Library, Testing/Debugging, Optimization, Packaging/Virtualenvs)",
}

RESULT_POINTS: dict[str, int] = {
    "Correct": 2,
    "Partially Correct": 1,
    "Incorrect": 0,
}


def _strip_code_fences(text: str) -> str:
    """Remove outer markdown code fences around JSON output if present."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_json_payload(raw_text: str) -> Any:
    """Safely extract a JSON list or dict from Gemini text output."""
    cleaned = _strip_code_fences(raw_text)
    for candidate in (cleaned,):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    start_arr = cleaned.find("[")
    end_arr = cleaned.rfind("]")
    if start_arr != -1 and end_arr > start_arr:
        try:
            return json.loads(cleaned[start_arr : end_arr + 1])
        except json.JSONDecodeError:
            pass

    start_obj = cleaned.find("{")
    end_obj = cleaned.rfind("}")
    if start_obj != -1 and end_obj > start_obj:
        try:
            return json.loads(cleaned[start_obj : end_obj + 1])
        except json.JSONDecodeError:
            pass

    # Fallback: recover individual JSON objects if an array was truncated
    recovered: list[dict[str, Any]] = []
    for match in re.finditer(r"\{[^{}]*\}", cleaned, flags=re.DOTALL):
        try:
            obj = json.loads(match.group(0))
            if isinstance(obj, dict):
                recovered.append(obj)
        except json.JSONDecodeError:
            continue
    return recovered if recovered else None


def build_practice_batch_prompt(
    topic: str,
    difficulty: str,
    batch_num: int,
    count: int,
    start_num: int,
    existing_titles: list[str],
) -> str:
    """Build a structured JSON prompt for one batch of interview practice questions."""
    end_num = start_num + count - 1
    category_focus = (
        f"Focus this batch on: {ALL_TOPICS_BATCH_PLAN.get(batch_num, 'Mixed Python Interview Topics')}."
        if topic == "All Python Topics"
        else f"Focus specifically on the Python topic: **{topic}**."
    )
    avoid_block = (
        "\nDo NOT repeat or create near-duplicates of these already generated titles:\n- "
        + "\n- ".join(existing_titles[-40:])
        if existing_titles
        else ""
    )
    return (
        "You are an expert Python technical interviewer creating an interview preparation set for "
        "college students, internship applicants, and entry-level software engineers.\n"
        f"Programming Language: Python\n"
        f"{category_focus}\n"
        f"Difficulty setting: {difficulty}\n"
        f"Generate exactly {count} unique, interview-relevant Python questions numbered {start_num} through {end_num}.\n\n"
        "Requirements:\n"
        "- Include a balanced mix of question types: Conceptual interview, Predict-the-output, "
        "Find-the-error, Write-a-program, Logical problem-solving, Data structures/algorithms, "
        "and Real-world Python scenarios.\n"
        "- Include original LeetCode-style interview pattern problems where relevant, using completely "
        "original wording (never copy copyrighted problem statements or solutions verbatim).\n"
        "- Do NOT reveal answers, solutions, or hints in any field.\n"
        "- Return ONLY a valid JSON array (no extra prose outside JSON). Each object must have:\n"
        '  "number" (int), "title" (str), "question_type" (str), "difficulty" (Beginner|Intermediate|Advanced), '
        '"concept" (str), "statement" (str), "examples" (str), "constraints" (str), "skills" (str).'
        f"{avoid_block}"
    )


def _parse_questions_batch(
    raw_text: str,
    start_num: int,
    existing_titles: set[str],
    fallback_topic: str,
    fallback_difficulty: str,
) -> tuple[list[dict[str, Any]], str | None]:
    """Validate and normalize a batch of questions from Gemini JSON output."""
    payload = _extract_json_payload(raw_text)
    if isinstance(payload, dict) and isinstance(payload.get("questions"), list):
        payload = payload["questions"]

    if not isinstance(payload, list) or not payload:
        return [], "Could not parse a valid question list from Gemini's response. You can retry this batch."

    normalized: list[dict[str, Any]] = []
    default_diff = "Intermediate" if fallback_difficulty == "Mixed Difficulty" else fallback_difficulty
    for item in payload:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        statement = str(item.get("statement", "") or item.get("problem_statement", "")).strip()
        if not title or not statement:
            continue

        norm_key = re.sub(r"\W+", " ", title.lower()).strip()
        if not norm_key or norm_key in existing_titles:
            continue
        existing_titles.add(norm_key)

        diff_val = str(item.get("difficulty", default_diff)).strip()
        if diff_val not in DIFFICULTIES:
            diff_val = default_diff

        normalized.append(
            {
                "number": start_num + len(normalized),
                "title": title,
                "question_type": str(item.get("question_type", "Interview Question")).strip() or "Interview Question",
                "difficulty": diff_val,
                "concept": str(item.get("concept", fallback_topic)).strip() or fallback_topic,
                "statement": statement,
                "examples": str(item.get("examples", "N/A")).strip() or "N/A",
                "constraints": str(item.get("constraints", "N/A")).strip() or "N/A",
                "skills": str(item.get("skills", "Python problem-solving")).strip() or "Python problem-solving",
            }
        )

    if not normalized:
        return [], "Gemini returned no new unique questions in this batch. Please retry."
    return normalized, None


def build_practice_eval_prompt(question: dict[str, Any], student_answer: str, topic: str) -> str:
    """Build a fair, concise Gemini evaluation prompt without executing code."""
    return (
        "You are evaluating a student's Python interview practice answer conceptually and logically.\n"
        "NEVER assume the student's code was executed.\n"
        "Grading rules:\n"
        "- Evaluate fairly; accept alternative valid Python solutions.\n"
        "- Do not mark an answer incorrect merely for different variable names or formatting.\n"
        "- Do not award points solely for surface similarity.\n"
        "- Explain mistakes clearly and concisely in beginner-friendly language.\n"
        "- Include time and space complexity where relevant.\n\n"
        f"Topic: {topic}\n"
        f"Question Title: {question['title']} ({question['difficulty']})\n"
        f"Concept: {question['concept']}\n"
        f"Problem Statement:\n{question['statement']}\n"
        f"Examples: {question['examples']}\n"
        f"Constraints: {question['constraints']}\n\n"
        f"Student Answer:\n```\n{student_answer}\n```\n\n"
        "Return ONLY valid JSON with these exact keys (keep explanations clear and concise):\n"
        '{"result": "Correct" | "Partially Correct" | "Incorrect", '
        '"explanation": "...", "what_was_correct": "...", "what_needs_improvement": "...", '
        '"example_solution": "...", "time_complexity": "...", "space_complexity": "...", '
        '"better_approach": "..."}'
    )


def _parse_evaluation_response(raw_text: str) -> dict[str, Any]:
    """Safely parse Gemini's evaluation JSON with graceful plain-text fallback."""
    payload = _extract_json_payload(raw_text)
    if isinstance(payload, dict) and payload.get("result"):
        raw_result = str(payload.get("result", "")).strip()
        if raw_result not in RESULT_POINTS:
            low = raw_result.lower()
            if "partial" in low:
                raw_result = "Partially Correct"
            elif "incorrect" in low or "wrong" in low:
                raw_result = "Incorrect"
            else:
                raw_result = "Correct" if "correct" in low else "Partially Correct"
        return {
            "result": raw_result,
            "points": RESULT_POINTS[raw_result],
            "explanation": str(payload.get("explanation", "")).strip() or "Evaluation completed.",
            "what_was_correct": str(payload.get("what_was_correct", "N/A")).strip() or "N/A",
            "what_needs_improvement": str(payload.get("what_needs_improvement", "None")).strip() or "None",
            "example_solution": str(payload.get("example_solution", "")).strip(),
            "time_complexity": str(payload.get("time_complexity", "N/A")).strip() or "N/A",
            "space_complexity": str(payload.get("space_complexity", "N/A")).strip() or "N/A",
            "better_approach": str(payload.get("better_approach", "N/A")).strip() or "N/A",
        }

    low_text = raw_text.lower()
    if "partially correct" in low_text:
        inferred = "Partially Correct"
    elif "incorrect" in low_text:
        inferred = "Incorrect"
    elif "correct" in low_text:
        inferred = "Correct"
    else:
        inferred = "Partially Correct"

    return {
        "result": inferred,
        "points": RESULT_POINTS[inferred],
        "explanation": raw_text.strip(),
        "what_was_correct": "See explanation above.",
        "what_needs_improvement": "See explanation above.",
        "example_solution": "",
        "time_complexity": "N/A",
        "space_complexity": "N/A",
        "better_approach": "N/A",
    }


def build_practice_hint_prompt(question: dict[str, Any], prior_hints: list[str]) -> str:
    """Build a progressive hint prompt that guides without spoiling the full solution."""
    hint_level = len(prior_hints) + 1
    prior_block = (
        "\nPrevious hints already shown to the student (do not repeat them; give the next logical clue):\n- "
        + "\n- ".join(prior_hints)
        if prior_hints
        else ""
    )
    return (
        "You are a supportive Python interview coach giving Hint "
        f"#{hint_level} for the question below.\n"
        "Rules:\n"
        "- Give a concise clue (2-4 sentences).\n"
        "- Mention which Python concept or pattern is helpful.\n"
        "- Guide the student toward the next step.\n"
        "- Do NOT reveal the complete final answer or full working code.\n\n"
        f"Question: {question['title']} ({question['difficulty']})\n"
        f"Concept: {question['concept']}\n"
        f"Statement: {question['statement']}\n"
        f"Examples: {question['examples']}"
        f"{prior_block}"
    )


def compute_practice_stats(practice: dict[str, Any]) -> dict[str, Any]:
    """Compute live scoring, accuracy, progress, and weak-concept recommendations."""
    questions: list[dict[str, Any]] = practice.get("questions", [])
    evaluations: dict[int, dict[str, Any]] = practice.get("evaluations", {})
    skipped_set = set(practice.get("skipped", []))

    correct = sum(1 for ev in evaluations.values() if ev.get("result") == "Correct")
    partial = sum(1 for ev in evaluations.values() if ev.get("result") == "Partially Correct")
    incorrect = sum(1 for ev in evaluations.values() if ev.get("result") == "Incorrect")
    score = (correct * 2) + partial
    evaluated_count = len(evaluations)
    completed = len(set(evaluations.keys()) | skipped_set)
    total_loaded = len(questions)
    progress_pct = round((completed / total_loaded) * 100, 1) if total_loaded else 0.0
    accuracy_pct = round((score / (evaluated_count * 2)) * 100, 1) if evaluated_count else 0.0

    weak_concepts: list[str] = []
    for q_idx, ev in evaluations.items():
        if ev.get("result") in ("Incorrect", "Partially Correct") and q_idx < len(questions):
            concept = questions[q_idx].get("concept", "").strip()
            if concept and concept not in weak_concepts:
                weak_concepts.append(concept)

    recommended: list[str] = []
    for concept in weak_concepts:
        c_low = concept.lower()
        for category, subtopics in PRACTICE_TOPIC_CATALOG.items():
            for sub in subtopics:
                if sub.lower() in c_low or c_low in sub.lower():
                    label = f"{category} — {sub}"
                    if label not in recommended:
                        recommended.append(label)
    if not recommended and weak_concepts:
        recommended = [f"Review: {c}" for c in weak_concepts[:4]]
    elif not recommended:
        recommended = [
            "Python Data Structures and Algorithms — Dynamic Programming",
            "Advanced Python — Decorators",
            "Python Internals and Practical Programming — Asynchronous Programming",
        ]

    return {
        "total_loaded": total_loaded,
        "completed": completed,
        "evaluated_count": evaluated_count,
        "correct": correct,
        "partially_correct": partial,
        "incorrect": incorrect,
        "skipped_count": len(skipped_set),
        "score": score,
        "max_score": PRACTICE_TOTAL_QUESTIONS * 2,
        "progress_pct": progress_pct,
        "accuracy_pct": accuracy_pct,
        "weak_concepts": weak_concepts,
        "recommended_topics": recommended[:6],
    }


def build_demo_test_cases(code: str, framework: str, difficulty: str) -> dict[str, Any]:
    """Inspect function signature safely via AST and build sample test cases."""
    tree, syntax_err = safe_parse_python(code)
    fn_name = "target_function"
    arg_count = 1
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                fn_name = node.name
                arg_count = max(1, len(node.args.args))
                break

    sample_args = ", ".join(["sample_input"] if arg_count == 1 else [f"arg_{i+1}" for i in range(arg_count)])
    cases = [
        {"type": "Normal Case", "input": f"{fn_name}({sample_args})", "expected": "Valid expected output for typical input"},
        {"type": "Edge Case", "input": f"{fn_name}(empty_or_zero)", "expected": "Graceful default or empty result"},
    ]
    if difficulty in ("Intermediate", "Advanced"):
        cases.append(
            {"type": "Boundary / Invalid Case", "input": f"{fn_name}(None_or_extreme)", "expected": "Raises ValueError / TypeError cleanly"}
        )

    if framework == "pytest":
        test_code = (
            "import pytest\n\n"
            f"def test_{fn_name}_normal_case():\n"
            f"    assert {fn_name} is not None\n\n"
            f"def test_{fn_name}_edge_case():\n"
            "    assert True\n"
        )
    elif framework == "unittest":
        test_code = (
            "import unittest\n\n"
            f"class Test{fn_name.title().replace('_', '')}(unittest.TestCase):\n"
            "    def test_normal_case(self):\n"
            f"        self.assertIsNotNone({fn_name})\n\n"
            "    def test_edge_case(self):\n"
            "        self.assertTrue(True)\n\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n"
        )
    else:
        test_code = (
            f"# Simple assert checks for {fn_name}\n"
            f"assert callable({fn_name}), 'Expected a callable function'\n"
            f"# assert {fn_name}(...) == expected_output\n"
        )

    return {
        "fn_name": fn_name,
        "has_def": tree is not None and any(isinstance(n, ast.FunctionDef) for n in ast.walk(tree)),
        "syntax_err": syntax_err,
        "cases": cases,
        "test_code": test_code,
    }


# ---------------------------------------------------------------------------
# Page Renderers
# ---------------------------------------------------------------------------
def render_home() -> None:
    """Render clean Home dashboard with feature descriptions, metrics, and recent history."""
    st.markdown(
        """
        <div class="hero-stage">
            <div class="hero-eyebrow">
                <span class="hero-eyebrow-dot"></span>
                <span>AI-Powered Python Learning Companion</span>
            </div>
            <h1 class="hero-title">
                <span class="hero-gradient-text">Master Python Logic.<br/>Build With Confidence.</span>
            </h1>
            <p class="hero-sub">
                Understand Python code step by step, find and fix bugs safely, learn core concepts,
                and sharpen your interview skills with 50 guided practice problems.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta1, cta2, cta3, cta4 = st.columns([1.4, 1.3, 1.3, 1.4], gap="small")
    with cta2:
        st.button(
            "Explain Code Now →",
            key="hero_cta_explain",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("Explain Code",),
        )
    with cta3:
        st.button(
            "Start Practice Problems",
            key="hero_cta_practice",
            use_container_width=True,
            on_click=navigate_to,
            args=("Practice Problems",),
        )

    render_interactive_3d_stage()

    history_count = len(st.session_state.history)
    practice_stats = compute_practice_stats(st.session_state.practice)
    m1, m2, m3, m4 = st.columns(4, gap="medium")
    metrics = [
        (m1, "Core AI Features", "4 Tools", "Gemini-powered learning"),
        (m2, "Learning History", str(history_count), "Recorded this session"),
        (m3, "Practice Score", f"{practice_stats['score']} / 100", "Current interview set"),
        (m4, "Code Safety", "Safe Mode", "Never executes user code"),
    ]
    for col, label, val, sub in metrics:
        with col:
            st.markdown(
                f"""
                <div class="metric-card-3d">
                    <div class="metric-label">{html.escape(label)}</div>
                    <div class="metric-value">{html.escape(val)}</div>
                    <div class="metric-sub">{html.escape(sub)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.subheader("Core Learning Features")
    core_cards = [
        ("Explain Code", "📘 Explain Code", "Get a simple introduction, step-by-step walkthrough, key Python concepts, and clear examples."),
        ("Find Bugs", "🛠️ Find Bugs", "Detect syntax, logical, and runtime errors, learn why they happen, and inspect corrected code."),
        ("Learn Concepts", "📚 Learn Concepts", "Learn any Python topic with simple definitions, line-by-line examples, pitfalls, and practice."),
        ("Practice Problems", "🧠 Practice Problems", "Solve 50 Python interview questions in 5 batches with AI grading, hints, and scoring."),
        ("Learning History", "🗂️ Learning History", "Revisit your explanations, bug fixes, lessons, and Practice Problems scores from this session."),
    ]
    row1 = st.columns(3, gap="medium")
    row2 = st.columns(2, gap="medium")
    for idx, (target_page, card_title, card_desc) in enumerate(core_cards):
        col = row1[idx] if idx < 3 else row2[idx - 3]
        with col:
            st.markdown(
                f"""
                <div class="mentor-card-3d" style="min-height: 118px;">
                    <h4 style="margin: 0 0 0.4rem 0; color: #F8FAFC;">{html.escape(card_title)}</h4>
                    <p style="margin: 0; color: #94A3B8; font-size: 0.9rem;">{html.escape(card_desc)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.button(
                f"Open {target_page}",
                key=f"dash_btn_{target_page}",
                use_container_width=True,
                on_click=navigate_to,
                args=(target_page,),
            )

    with st.expander("Additional Practice Utilities (Improve Code & Test Cases)"):
        u1, u2 = st.columns(2, gap="medium")
        with u1:
            st.caption("Review PEP 8 style, readability, and refactoring ideas.")
            st.button("Open Improve Code", key="dash_btn_Improve Code", use_container_width=True, on_click=navigate_to, args=("Improve Code",))
        with u2:
            st.caption("Generate sample pytest, unittest, or assert test templates.")
            st.button("Open Generate Test Cases", key="dash_btn_Generate Test Cases", use_container_width=True, on_click=navigate_to, args=("Generate Test Cases",))

    st.subheader("Quick Start Guide")
    st.markdown(
        """
        <div class="mentor-card-3d" style="padding: 1rem 1.25rem;">
            <p style="margin: 0.15rem 0; color: #CBD5E1;">1. <strong>Understand existing code:</strong> Open <strong>Explain Code</strong> and paste any Python snippet.</p>
            <p style="margin: 0.15rem 0; color: #CBD5E1;">2. <strong>Debug broken code:</strong> Open <strong>Find Bugs</strong> to locate syntax, logic, or runtime issues.</p>
            <p style="margin: 0.15rem 0; color: #CBD5E1;">3. <strong>Study a topic:</strong> Open <strong>Learn Concepts</strong> and pick Beginner, Intermediate, or Advanced.</p>
            <p style="margin: 0.15rem 0; color: #CBD5E1;">4. <strong>Prepare for interviews:</strong> Open <strong>Practice Problems</strong> to solve 50 questions and track your score in <strong>Learning History</strong>.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Recent Learning Activity")
    if not st.session_state.history:
        st.info("No activity yet. Try Explain Code, Find Bugs, Learn Concepts, or Practice Problems to build your session history.")
    else:
        for item in st.session_state.history[:3]:
            st.markdown(
                f"""
                <div class="line-row-3d">
                    <div class="line-code">[{html.escape(item['timestamp'])}] {html.escape(item['feature'])} · {html.escape(item['difficulty'])}</div>
                    <div class="line-desc">{html.escape(item['input_preview'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def build_explain_prompt(code: str, difficulty: str, detail_mode: str) -> str:
    """Build a concise, beginner-friendly Gemini prompt for explaining Python code."""
    return (
        "You are AI Code Mentor, a clear and patient Python tutor for students and beginners.\n"
        f"Target audience level: {difficulty}\n"
        f"Requested format: {detail_mode}\n\n"
        "Explain the following Python code in concise, beginner-friendly Markdown. "
        "Avoid unnecessary filler and use these clean headings:\n"
        "### 1. Simple Introduction\n"
        "Explain in 1–2 sentences what the code does overall.\n\n"
        "### 2. Step-by-Step Explanation\n"
        "Walk through the code step by step in logical execution order.\n\n"
        "### 3. Important Python Concepts\n"
        "Briefly explain the key Python concepts used (variables, loops, functions, etc.).\n\n"
        "### 4. Small Example & Expected Output\n"
        "Show a brief input/output example or small illustration where useful (do not assume code was executed).\n\n"
        "Python code:\n"
        "```python\n"
        f"{code}\n"
        "```"
    )


def _is_ai_error_response(text: str) -> bool:
    """Detect safe error messages returned by ai_service.generate_ai_response."""
    error_prefixes = (
        "Error:",
        "Please enter a non-empty prompt",
        "Gemini API error",
        "Connection error:",
        "No response text was returned",
        "An unexpected error occurred",
    )
    return text.startswith(error_prefixes)


def render_explain_code() -> None:
    """Render Explain Code page connected to Gemini API via ai_service."""
    render_page_header("Explain Code")

    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        st.button(
            "Load Sample: Factorial Loop",
            use_container_width=True,
            on_click=set_state_value,
            args=("explain_code_input", SAMPLE_EXPLAIN_SNIPPETS["Factorial Loop"]),
        )
    with c2:
        st.button(
            "Load Sample: List Comprehension",
            use_container_width=True,
            on_click=set_state_value,
            args=("explain_code_input", SAMPLE_EXPLAIN_SNIPPETS["Filter Even Numbers"]),
        )
    with c3:
        st.button(
            "Clear Input",
            use_container_width=True,
            on_click=set_state_value,
            args=("explain_code_input", ""),
        )

    code_input = st.text_area(
        "Paste Python Code to Explain",
        key="explain_code_input",
        height=210,
        placeholder="def add(a, b):\n    return a + b",
        help="Your code is sent as text for explanation only and is never executed.",
    )

    opt_col1, opt_col2 = st.columns(2, gap="medium")
    with opt_col1:
        difficulty = st.selectbox("Explanation Difficulty", DIFFICULTIES, index=0, key="explain_diff")
    with opt_col2:
        detail_mode = st.radio(
            "Explanation Format",
            ["Full Overview + Line-by-Line", "Line-by-Line Only", "High-Level Summary Only"],
            horizontal=True,
            key="explain_mode",
        )

    if st.button("Explain Code", type="primary", key="explain_submit"):
        valid, err_msg = validate_code_input(code_input, "Python code")
        if not valid:
            st.error(err_msg)
        else:
            prompt = build_explain_prompt(code_input, difficulty, detail_mode)
            with st.spinner("Generating explanation with Gemini..."):
                ai_response = generate_ai_response(prompt)

            if _is_ai_error_response(ai_response):
                st.error(ai_response)
            else:
                cleaned_ai = _normalize_ai_markdown(ai_response)
                _, syntax_err = safe_parse_python(code_input)
                concepts = extract_concepts(code_input)
                lines = code_input.splitlines()
                st.session_state.results["explain"] = {
                    "ai_response": cleaned_ai,
                    "concepts": concepts,
                    "mode": detail_mode,
                    "syntax_warning": (
                        f"Syntax notice on line {syntax_err.lineno}: {syntax_err.msg}"
                        if syntax_err
                        else ""
                    ),
                    "line_items": [
                        {
                            "line_no": idx,
                            "code": ln if ln.strip() else "(blank line)",
                            "explanation": describe_python_line(ln, difficulty),
                        }
                        for idx, ln in enumerate(lines, start=1)
                    ],
                }
                record_history(
                    "Explain Code",
                    difficulty,
                    code_input,
                    f"Generated Gemini AI explanation ({detail_mode}, {len(lines)} lines).",
                    ai_response=cleaned_ai,
                )

    result = st.session_state.results.get("explain")
    if result:
        st.markdown("---")
        render_sample_output_pill("Gemini AI Explanation")
        if result["syntax_warning"]:
            st.warning(result["syntax_warning"])

        tags_html = "".join(f'<span class="tag-pill">{html.escape(t)}</span>' for t in result["concepts"])
        st.markdown(f'<div style="margin-bottom: 0.75rem;">{tags_html}</div>', unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown(result["ai_response"])

        if result["mode"] in ("Full Overview + Line-by-Line", "Line-by-Line Only") and result.get("line_items"):
            with st.expander("Interactive Line-by-Line Stepper (Quick Visual Guide)"):
                total_lines = len(result["line_items"])
                active_line = 1
                if total_lines > 1:
                    active_line = st.slider(
                        "Step Through Line",
                        min_value=1,
                        max_value=total_lines,
                        value=1,
                        key="explain_line_stepper",
                    )
                for item in result["line_items"]:
                    active_cls = " line-row-active" if item["line_no"] == active_line else ""
                    badge = " · ACTIVE STEP" if item["line_no"] == active_line else ""
                    st.markdown(
                        f"""
                        <div class="line-row-3d{active_cls}">
                            <div class="line-code">Line {item['line_no']}{badge}: {html.escape(item['code'])}</div>
                            <div class="line-desc">{html.escape(item['explanation'])}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )


def build_find_bugs_prompt(code: str, traceback_text: str, difficulty: str) -> str:
    """Build a concise, structured Gemini prompt for finding and fixing Python bugs."""
    traceback_section = (
        f"\nReported error or traceback from user:\n```\n{traceback_text.strip()}\n```\n"
        if traceback_text.strip()
        else ""
    )
    return (
        "You are AI Code Mentor, a supportive Python debugging assistant for beginners and students.\n"
        f"Target explanation depth: {difficulty}\n\n"
        "Inspect the Python code below without assuming it was executed. Keep your explanation concise, "
        "clear, and beginner-friendly using these exact headings:\n"
        "### 1. Errors Identified (Syntax, Logical, and Potential Runtime)\n"
        "List any syntax errors, logical bugs, and potential runtime errors (or state clearly if none were found).\n\n"
        "### 2. Why Each Error Happens\n"
        "Explain the root cause of each error in simple plain English.\n\n"
        "### 3. Corrected Code\n"
        "Provide the fixed Python code inside a fenced ```python code block.\n\n"
        "### 4. Explanation of the Correction\n"
        "Briefly explain what changed and why the fix resolves each issue.\n\n"
        "Python code:\n"
        "```python\n"
        f"{code}\n"
        "```"
        f"{traceback_section}"
    )


def render_find_bugs() -> None:
    """Render Find Bugs page connected to Gemini API via ai_service."""
    render_page_header("Find Bugs")

    b1, b2, b3, b4 = st.columns(4, gap="small")
    for col, (label, pair) in zip([b1, b2, b3], SAMPLE_ERROR_SNIPPETS.items()):
        with col:
            st.button(
                f"Sample: {label}",
                use_container_width=True,
                on_click=load_error_sample,
                args=(pair[0], pair[1]),
            )
    with b4:
        st.button(
            "Clear Inputs",
            use_container_width=True,
            on_click=load_error_sample,
            args=("", ""),
        )

    col_left, col_right = st.columns([3, 2], gap="medium")
    with col_left:
        code_input = st.text_area(
            "Python Code Snippet",
            key="errors_code_input",
            height=210,
            placeholder="Paste the Python code you want to check for bugs...",
            help="Your code is sent as text for analysis only and is never executed.",
        )
    with col_right:
        trace_input = st.text_area(
            "Error Message / Traceback (Optional)",
            key="errors_trace_input",
            height=210,
            placeholder="e.g. IndexError: list index out of range",
        )

    difficulty = st.selectbox("Explanation Depth", DIFFICULTIES, index=0, key="errors_diff")

    if st.button("Find Bugs", type="primary", key="errors_submit"):
        valid, err_msg = validate_code_input(code_input, "Python code")
        if not valid:
            st.error(err_msg)
        elif len(trace_input) > MAX_CODE_CHARS:
            st.error(f"Error message exceeds the {MAX_CODE_CHARS:,}-character limit.")
        else:
            prompt = build_find_bugs_prompt(code_input, trace_input, difficulty)
            with st.spinner("Scanning your Python code for bugs with Gemini..."):
                ai_response = generate_ai_response(prompt)

            if _is_ai_error_response(ai_response):
                st.error(ai_response)
            else:
                cleaned_ai = _normalize_ai_markdown(ai_response)
                _, syntax_err = safe_parse_python(code_input)
                st.session_state.results["errors"] = {
                    "ai_response": cleaned_ai,
                    "syntax_warning": (
                        f"Static syntax check noticed: {type(syntax_err).__name__} on line {syntax_err.lineno}: {syntax_err.msg}"
                        if syntax_err
                        else ""
                    ),
                }
                record_history(
                    "Find Bugs",
                    difficulty,
                    code_input,
                    "Completed Gemini Find Bugs analysis.",
                    ai_response=cleaned_ai,
                )

    analysis = st.session_state.results.get("errors")
    if analysis:
        st.markdown("---")
        render_sample_output_pill("Gemini Bug Analysis")
        if analysis.get("syntax_warning"):
            st.warning(analysis["syntax_warning"])
        with st.container(border=True):
            st.markdown(analysis["ai_response"])


def build_learn_concepts_prompt(topic: str, difficulty: str) -> str:
    """Build a concise, beginner-friendly Gemini prompt for teaching a Python concept."""
    return (
        "You are AI Code Mentor, a clear and encouraging Python educator for students and beginners.\n"
        f"Topic: {topic}\n"
        f"Difficulty level: {difficulty}\n\n"
        f"Tailor the explanation to **{difficulty}** level. Keep explanations concise, well-formatted, "
        "and easy to read using these exact headings:\n"
        "### A. Simple Definition\n"
        "Give a short 1–2 sentence definition.\n\n"
        "### B. Concept Explanation\n"
        "Explain how it works clearly without unnecessary length.\n\n"
        "### C. Python Examples\n"
        "Provide 1–2 concise, clear Python examples inside a fenced ```python code block.\n\n"
        "### D. Line-by-Line Code Explanation\n"
        "Explain each important line of the example briefly.\n\n"
        "### E. Common Mistakes\n"
        "List common mistakes beginners make and how to avoid them.\n\n"
        "### F. Practice Question\n"
        "Provide one short hands-on practice question for the learner to try."
    )


def render_learn_concepts() -> None:
    """Render Learn Concepts page connected to Gemini API via ai_service."""
    render_page_header("Learn Concepts")

    q1, q2, q3, q4 = st.columns(4, gap="small")
    with q1:
        st.button(
            "Topic: For Loops",
            use_container_width=True,
            on_click=set_state_value,
            args=("concepts_topic_input", "For Loops"),
        )
    with q2:
        st.button(
            "Topic: Functions",
            use_container_width=True,
            on_click=set_state_value,
            args=("concepts_topic_input", "Functions and Return Values"),
        )
    with q3:
        st.button(
            "Topic: Dictionaries",
            use_container_width=True,
            on_click=set_state_value,
            args=("concepts_topic_input", "Python Dictionaries"),
        )
    with q4:
        st.button(
            "Clear Topic",
            use_container_width=True,
            on_click=set_state_value,
            args=("concepts_topic_input", ""),
        )

    col_topic, col_diff = st.columns([2, 1], gap="medium")
    with col_topic:
        topic_input = st.text_input(
            "Programming Topic",
            key="concepts_topic_input",
            placeholder="e.g., List Comprehensions, Recursion, Exception Handling",
            help="Enter any Python or programming concept you want to learn.",
        )
    with col_diff:
        difficulty = st.selectbox("Difficulty Level", DIFFICULTIES, index=0, key="concepts_diff")

    if st.button("Generate Explanation", type="primary", key="concepts_submit"):
        clean_topic = topic_input.strip()
        if not clean_topic:
            st.error("Please enter a programming topic before clicking Generate Explanation.")
        elif len(clean_topic) < 2:
            st.error("Topic is too short. Please enter at least 2 characters.")
        elif len(clean_topic) > 200:
            st.error("Topic is too long. Please keep it under 200 characters.")
        else:
            prompt = build_learn_concepts_prompt(clean_topic, difficulty)
            with st.spinner("Generating concept explanation with Gemini..."):
                ai_response = generate_ai_response(prompt)

            if _is_ai_error_response(ai_response):
                st.error(ai_response)
            else:
                cleaned_ai = _normalize_ai_markdown(ai_response)
                st.session_state.results["concepts"] = {
                    "topic": clean_topic,
                    "difficulty": difficulty,
                    "ai_response": cleaned_ai,
                }
                record_history(
                    "Learn Concepts",
                    difficulty,
                    clean_topic,
                    f"Generated {difficulty}-level Gemini lesson on {clean_topic}.",
                    ai_response=cleaned_ai,
                )

    result = st.session_state.results.get("concepts")
    if result:
        st.markdown("---")
        render_sample_output_pill("Gemini Concept Guide")
        st.caption(f"Topic: **{result['topic']}** · Difficulty: **{result['difficulty']}**")
        with st.container(border=True):
            st.markdown(result["ai_response"])


def render_improve_code() -> None:
    """Render Improve Code page with animated quality meters and 3D review cards."""
    render_page_header("Improve Code")

    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        st.button(
            "Sample: Manual Sum Loop",
            use_container_width=True,
            on_click=set_state_value,
            args=("improve_code_input", SAMPLE_IMPROVE_SNIPPETS["Manual Sum Loop"]),
        )
    with c2:
        st.button(
            "Sample: Nested Conditionals",
            use_container_width=True,
            on_click=set_state_value,
            args=("improve_code_input", SAMPLE_IMPROVE_SNIPPETS["Nested Conditionals"]),
        )
    with c3:
        st.button(
            "Clear Code",
            use_container_width=True,
            on_click=set_state_value,
            args=("improve_code_input", ""),
        )

    code_input = st.text_area(
        "Python Code to Review",
        key="improve_code_input",
        height=200,
        placeholder="Paste working Python code you want to make cleaner or faster...",
    )

    f_col1, f_col2 = st.columns([2, 1], gap="medium")
    with f_col1:
        focus_areas = st.multiselect(
            "Improvement Focus Areas",
            ["Readability & PEP 8", "Performance", "Pythonic Idioms", "Edge-Case Safety"],
            default=["Readability & PEP 8", "Pythonic Idioms"],
            key="improve_focus",
        )
    with f_col2:
        difficulty = st.selectbox("Target Level", DIFFICULTIES, index=0, key="improve_diff")

    if st.button("Suggest Improvements", type="primary", key="improve_submit"):
        valid, err_msg = validate_code_input(code_input, "Python code")
        if not valid:
            st.error(err_msg)
        elif not focus_areas:
            st.error("Please select at least one improvement focus area.")
        else:
            _, syntax_err = safe_parse_python(code_input)
            res = build_demo_improvements(code_input, focus_areas, difficulty)
            res["syntax_note"] = (
                f"Syntax issue detected near line {syntax_err.lineno}; fix syntax before refactoring."
                if syntax_err
                else ""
            )
            st.session_state.results["improve"] = res
            record_history("Improve Code", difficulty, code_input, res["summary"])

    res = st.session_state.results.get("improve")
    if res:
        st.markdown("---")
        render_sample_output_pill("Sample Code Review")
        if res.get("syntax_note"):
            st.warning(res["syntax_note"])

        s_cols = st.columns(3, gap="medium")
        for col, (metric_name, score) in zip(s_cols, res["scores"].items()):
            with col:
                st.markdown(
                    f"""
                    <div class="metric-card-3d">
                        <div class="metric-label">{html.escape(metric_name)}</div>
                        <div class="metric-value">{score}%</div>
                        <div class="meter-track"><div class="meter-fill" style="width: {score}%;"></div></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        for item in res["suggestions"]:
            st.markdown(
                f"""
                <div class="mentor-card-3d">
                    <span class="tag-pill">{html.escape(item['category'])}</span>
                    <p style="color: #F8FAFC; margin: 0.35rem 0 0.3rem 0;"><strong>Observation:</strong> {html.escape(item['finding'])}</p>
                    <p style="color: #CBD5E1; margin: 0;"><strong>Recommendation:</strong> {html.escape(item['action'])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("**Refactored Example**")
        st.code(res["refactored_code"], language="python")


def _build_topic_options() -> list[str]:
    """Build searchable topic options across all 7 Python catalog categories."""
    options = ["All Python Topics", "Custom Topic (Enter Manually)"]
    for category, subtopics in PRACTICE_TOPIC_CATALOG.items():
        options.append(f"{category} — All Topics")
        for sub in subtopics:
            options.append(f"{category} — {sub}")
    return options


def _sync_practice_answer(idx: int) -> None:
    """Persist the currently typed answer into practice session state."""
    widget_key = f"practice_answer_widget_{idx}"
    if widget_key in st.session_state:
        st.session_state.practice["answers"][idx] = st.session_state[widget_key]


def _move_practice_question(delta: int) -> None:
    """Callback to move between questions while saving current answer."""
    practice = st.session_state.practice
    idx = practice["current_index"]
    _sync_practice_answer(idx)
    total = len(practice["questions"])
    if total > 0:
        practice["current_index"] = max(0, min(total - 1, idx + delta))
        practice["show_report"] = False


def _skip_practice_question() -> None:
    """Callback to mark current question skipped (0 pts) and advance."""
    practice = st.session_state.practice
    idx = practice["current_index"]
    _sync_practice_answer(idx)
    if idx not in practice["evaluations"] and idx not in practice["skipped"]:
        practice["skipped"].append(idx)
    total = len(practice["questions"])
    if idx + 1 < total:
        practice["current_index"] = idx + 1
    else:
        practice["show_report"] = True


def _generate_remaining_batches(practice: dict[str, Any]) -> tuple[bool, str]:
    """Generate remaining question batches (10 per batch, up to 50) using Gemini."""
    topic = practice["topic"]
    difficulty = practice["difficulty"]
    questions: list[dict[str, Any]] = practice["questions"]
    existing_titles = {
        re.sub(r"\W+", " ", q["title"].lower()).strip()
        for q in questions
    }

    progress_bar = st.progress(len(questions) / PRACTICE_TOTAL_QUESTIONS)
    start_batch = practice["batches_loaded"] + 1

    for batch_num in range(start_batch, PRACTICE_NUM_BATCHES + 1):
        if len(questions) >= PRACTICE_TOTAL_QUESTIONS:
            break
        remaining = PRACTICE_TOTAL_QUESTIONS - len(questions)
        batch_count = min(PRACTICE_BATCH_SIZE, remaining)
        start_num = len(questions) + 1
        prompt = build_practice_batch_prompt(
            topic=topic,
            difficulty=difficulty,
            batch_num=batch_num,
            count=batch_count,
            start_num=start_num,
            existing_titles=[q["title"] for q in questions],
        )
        with st.spinner(
            f"Generating Batch {batch_num} of {PRACTICE_NUM_BATCHES} "
            f"(Questions {start_num}–{start_num + batch_count - 1}) with Gemini..."
        ):
            raw = generate_ai_response(prompt)

        if _is_ai_error_response(raw):
            progress_bar.empty()
            return False, raw

        parsed, parse_err = _parse_questions_batch(
            raw,
            start_num=start_num,
            existing_titles=existing_titles,
            fallback_topic=topic,
            fallback_difficulty=difficulty,
        )
        if parse_err:
            progress_bar.empty()
            return False, parse_err

        questions.extend(parsed[:remaining])
        practice["batches_loaded"] = batch_num
        progress_bar.progress(min(1.0, len(questions) / PRACTICE_TOTAL_QUESTIONS))

    # Top up up to 2 times if deduplication left fewer than 50 unique questions
    topup_attempts = 0
    while len(questions) < PRACTICE_TOTAL_QUESTIONS and topup_attempts < 2:
        topup_attempts += 1
        needed = min(PRACTICE_BATCH_SIZE, PRACTICE_TOTAL_QUESTIONS - len(questions))
        start_num = len(questions) + 1
        prompt = build_practice_batch_prompt(
            topic=topic,
            difficulty=difficulty,
            batch_num=((start_num - 1) // PRACTICE_BATCH_SIZE) + 1,
            count=needed,
            start_num=start_num,
            existing_titles=[q["title"] for q in questions],
        )
        with st.spinner(f"Completing remaining {needed} unique questions ({start_num}–{PRACTICE_TOTAL_QUESTIONS})..."):
            raw = generate_ai_response(prompt)
        if _is_ai_error_response(raw):
            break
        parsed, _ = _parse_questions_batch(
            raw,
            start_num=start_num,
            existing_titles=existing_titles,
            fallback_topic=topic,
            fallback_difficulty=difficulty,
        )
        if not parsed:
            break
        questions.extend(parsed[:needed])
        progress_bar.progress(min(1.0, len(questions) / PRACTICE_TOTAL_QUESTIONS))

    progress_bar.empty()
    return True, ""


def _render_practice_report(practice: dict[str, Any], stats: dict[str, Any]) -> None:
    """Render the final performance report card for Practice Problems."""
    st.markdown("---")
    render_sample_output_pill("Final Performance Report")
    st.markdown(
        f"""
        <div class="mentor-card-3d">
            <h3 style="margin-top: 0; color: #F8FAFC;">Interview Practice Summary — {html.escape(practice['topic'])}</h3>
            <p style="color: #A78BFA; font-size: 1.05rem; margin-bottom: 0.75rem;">
                <strong>Total Score:</strong> {stats['score']} / {stats['max_score']} &nbsp;·&nbsp;
                <strong>Accuracy:</strong> {stats['accuracy_pct']}% &nbsp;·&nbsp;
                <strong>Completed:</strong> {stats['completed']} / {stats['total_loaded']}
            </p>
            <p style="color: #CBD5E1; margin-bottom: 0;">
                Correct: <strong>{stats['correct']}</strong> &nbsp;|&nbsp;
                Partially Correct: <strong>{stats['partially_correct']}</strong> &nbsp;|&nbsp;
                Incorrect: <strong>{stats['incorrect']}</strong> &nbsp;|&nbsp;
                Skipped: <strong>{stats['skipped_count']}</strong>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c_left, c_right = st.columns(2, gap="medium")
    with c_left:
        st.markdown("#### Concepts Needing Improvement")
        if stats["weak_concepts"]:
            for concept in stats["weak_concepts"]:
                st.markdown(f"- {concept}")
        else:
            st.success("No weak concepts flagged yet — strong accuracy across attempted questions!")
    with c_right:
        st.markdown("#### Recommended Topics for Further Practice")
        for rec in stats["recommended_topics"]:
            st.markdown(f"- {rec}")

    if st.button("Back to Questions", key="practice_back_to_questions"):
        practice["show_report"] = False
        st.rerun()


def render_practice_problems() -> None:
    """Render Practice Problems — 50-question Python interview preparation system."""
    render_page_header("Practice Problems")
    practice = st.session_state.practice

    # Setup Panel
    with st.container(border=True):
        s1, s2, s3, s4 = st.columns([0.9, 2.2, 1.3, 1.1], gap="medium")
        with s1:
            st.selectbox("Language", ["Python"], index=0, disabled=True, key="practice_language")
        with s2:
            selected_option = st.selectbox(
                "Topic Catalog (Searchable)",
                _build_topic_options(),
                key="practice_topic_select",
                help="Choose All Python Topics, a category/subtopic, or Custom Topic.",
            )
        with s3:
            difficulty = st.selectbox(
                "Difficulty",
                PRACTICE_DIFFICULTIES,
                index=0,
                key="practice_diff_select",
            )
        with s4:
            st.metric("Question Set", "50", "5 × 10 batches")

        custom_topic = st.text_input(
            "Manual / Custom Python Topic (Required for Custom Topic, or overrides dropdown)",
            key="practice_custom_topic",
            placeholder="e.g., Sliding Window, Python Generators, Binary Trees",
        )

        if st.button("Generate 50 Questions", type="primary", key="practice_generate_btn"):
            typed = custom_topic.strip()
            if selected_option == "Custom Topic (Enter Manually)" and len(typed) < 2:
                st.error("Please enter a valid Python topic (at least 2 characters).")
            elif typed and len(typed) < 2:
                st.error("Custom topic must be at least 2 characters long.")
            elif len(typed) > 150:
                st.error("Custom topic must be 150 characters or fewer.")
            else:
                chosen_topic = typed if typed else selected_option
                for k in list(st.session_state.keys()):
                    if k.startswith("practice_answer_widget_"):
                        del st.session_state[k]
                practice.update(
                    {
                        "session_uid": datetime.now().strftime("%Y%m%d%H%M%S%f"),
                        "topic": chosen_topic,
                        "difficulty": difficulty,
                        "questions": [],
                        "batches_loaded": 0,
                        "current_index": 0,
                        "answers": {},
                        "evaluations": {},
                        "hints": {},
                        "skipped": [],
                        "show_report": False,
                    }
                )
                ok, err = _generate_remaining_batches(practice)
                if not ok:
                    st.error(err)
                    if practice["questions"]:
                        st.info(
                            f"Preserved {len(practice['questions'])} generated question(s). "
                            "Click 'Continue Remaining Batches' below to resume."
                        )
                else:
                    record_history(
                        "Practice Problems",
                        difficulty,
                        chosen_topic,
                        f"Generated {len(practice['questions'])} Python interview questions on {chosen_topic}.",
                        ai_response=f"Created 50-question interview practice session on '{chosen_topic}' ({difficulty}).",
                        dedup_id=f"practice_gen_{practice['session_uid']}",
                    )

    questions = practice.get("questions", [])
    if not questions:
        st.info(
            "Select any Python topic (or **All Python Topics**) and click **Generate 50 Questions** "
            "to launch a 50-question interview practice session."
        )
        return

    if len(questions) < PRACTICE_TOTAL_QUESTIONS:
        col_warn, col_resume = st.columns([3, 1.3], gap="medium")
        with col_warn:
            st.warning(
                f"Loaded {len(questions)}/{PRACTICE_TOTAL_QUESTIONS} questions across "
                f"{practice['batches_loaded']}/{PRACTICE_NUM_BATCHES} batches."
            )
        with col_resume:
            if st.button("Continue Remaining Batches", key="practice_resume_batches", use_container_width=True):
                ok, err = _generate_remaining_batches(practice)
                if not ok:
                    st.error(err)
                else:
                    st.rerun()

    stats = compute_practice_stats(practice)
    idx = max(0, min(len(questions) - 1, practice["current_index"]))
    practice["current_index"] = idx
    q = questions[idx]

    # Live Scoreboard & Progress Bar
    m1, m2, m3, m4, m5, m6 = st.columns(6, gap="small")
    m1.metric("Question", f"{idx + 1} / {len(questions)}")
    m2.metric("Completed", f"{stats['completed']} / {len(questions)}")
    m3.metric("Correct", str(stats["correct"]))
    m4.metric("Partial", str(stats["partially_correct"]))
    m5.metric("Incorrect", str(stats["incorrect"]))
    m6.metric("Score", f"{stats['score']} / {stats['max_score']}")
    st.progress(min(1.0, stats["progress_pct"] / 100.0), text=f"Progress: {stats['progress_pct']}%")

    all_done = stats["completed"] >= len(questions) and len(questions) > 0
    if (practice.get("show_report") or all_done) and stats["completed"] > 0:
        report_md = (
            f"**Score:** {stats['score']} / {stats['max_score']} ({stats['accuracy_pct']}% accuracy)\n\n"
            f"- Completed: {stats['completed']} / {stats['total_loaded']}\n"
            f"- Correct: {stats['correct']} | Partially Correct: {stats['partially_correct']} | "
            f"Incorrect: {stats['incorrect']} | Skipped: {stats['skipped_count']}\n"
            f"- Recommended Topics: {', '.join(stats['recommended_topics'])}"
        )
        record_history(
            "Practice Problems",
            practice["difficulty"],
            f"Score Report — {practice['topic']}",
            f"Score {stats['score']}/{stats['max_score']} ({stats['accuracy_pct']}% accuracy, {stats['completed']}/{stats['total_loaded']} completed).",
            ai_response=report_md,
            dedup_id=f"practice_report_{practice.get('session_uid', 'default')}_{stats['score']}_{stats['completed']}",
        )
    if practice.get("show_report") or all_done:
        _render_practice_report(practice, stats)
        if practice.get("show_report"):
            return

    # Single Question Card
    st.markdown(
        f"""
        <div class="mentor-card-3d">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.5rem;">
                <span class="sample-pill" style="margin-bottom:0;">Question {idx + 1} / {len(questions)} · {html.escape(q['difficulty'])}</span>
                <span class="tag-pill" style="margin-bottom:0;">{html.escape(q['question_type'])}</span>
            </div>
            <h3 style="margin: 0.2rem 0 0.45rem 0; color: #F8FAFC;">{html.escape(q['title'])}</h3>
            <p style="color: #A78BFA; font-size: 0.88rem; margin-bottom: 0.65rem;">
                <strong>Topic:</strong> {html.escape(practice['topic'])} &nbsp;·&nbsp;
                <strong>Concept:</strong> {html.escape(q['concept'])} &nbsp;·&nbsp;
                <strong>Skills:</strong> {html.escape(q['skills'])}
            </p>
            <p style="color: #E2E8F0; font-size: 0.98rem; line-height: 1.55; margin-bottom: 0.7rem;">{html.escape(q['statement'])}</p>
            <p style="color: #CBD5E1; font-size: 0.9rem; margin-bottom: 0.35rem;"><strong>Examples:</strong> {html.escape(q['examples'])}</p>
            <p style="color: #94A3B8; font-size: 0.88rem; margin-bottom: 0;"><strong>Constraints:</strong> {html.escape(q['constraints'])}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    widget_key = f"practice_answer_widget_{idx}"
    if widget_key not in st.session_state:
        st.session_state[widget_key] = practice["answers"].get(idx, "")

    answer_text = st.text_area(
        "Your Answer (Python code or conceptual explanation)",
        key=widget_key,
        height=180,
        placeholder="Write your Python solution or explanation here (never executed)...",
    )
    practice["answers"][idx] = answer_text

    # Action & Navigation Bar
    n1, n2, n3, n4, n5, n6 = st.columns([1.15, 1.25, 1.0, 1.05, 1.0, 1.15], gap="small")
    with n1:
        st.button(
            "Previous Question",
            key="practice_prev_btn",
            disabled=idx == 0,
            use_container_width=True,
            on_click=_move_practice_question,
            args=(-1,),
        )
    with n2:
        submit_clicked = st.button(
            "Submit Answer",
            key="practice_submit_btn",
            type="primary",
            use_container_width=True,
        )
    with n3:
        hint_clicked = st.button(
            "Get Hint",
            key="practice_hint_btn",
            use_container_width=True,
        )
    with n4:
        st.button(
            "Skip Question",
            key="practice_skip_btn",
            use_container_width=True,
            on_click=_skip_practice_question,
        )
    with n5:
        st.button(
            "Next Question",
            key="practice_next_btn",
            disabled=idx >= len(questions) - 1,
            use_container_width=True,
            on_click=_move_practice_question,
            args=(1,),
        )
    with n6:
        if st.button("Final Report", key="practice_report_btn", use_container_width=True):
            practice["show_report"] = True
            st.rerun()

    if hint_clicked:
        prior_hints = practice["hints"].get(idx, [])
        hint_prompt = build_practice_hint_prompt(q, prior_hints)
        with st.spinner("Generating hint with Gemini..."):
            hint_resp = generate_ai_response(hint_prompt)
        if _is_ai_error_response(hint_resp):
            st.error(hint_resp)
        else:
            practice["hints"].setdefault(idx, []).append(hint_resp.strip())

    if submit_clicked:
        _sync_practice_answer(idx)
        submitted = practice["answers"].get(idx, "").strip()
        if not submitted:
            st.error("Please enter your answer before clicking Submit Answer.")
        else:
            eval_prompt = build_practice_eval_prompt(q, submitted, practice["topic"])
            with st.spinner("Evaluating your answer with Gemini..."):
                raw_eval = generate_ai_response(eval_prompt)
            if _is_ai_error_response(raw_eval):
                st.error(raw_eval)
            else:
                parsed_eval = _parse_evaluation_response(raw_eval)
                practice["evaluations"][idx] = parsed_eval
                if idx in practice["skipped"]:
                    practice["skipped"].remove(idx)
                eval_summary_md = (
                    f"**Question:** {q['title']}\n\n"
                    f"**Result:** {parsed_eval['result']} (+{parsed_eval['points']} pts)\n\n"
                    f"**Explanation:** {parsed_eval['explanation']}\n\n"
                    f"**Complexity:** Time `{parsed_eval['time_complexity']}` · Space `{parsed_eval['space_complexity']}`"
                )
                record_history(
                    "Practice Problems",
                    q["difficulty"],
                    f"Q{idx + 1}: {q['title']}\n\n{submitted}",
                    f"Evaluated as {parsed_eval['result']} (+{parsed_eval['points']} pts).",
                    ai_response=eval_summary_md,
                    dedup_id=f"practice_eval_{practice.get('session_uid', 'default')}_{idx}_{parsed_eval['result']}",
                )
                st.rerun()

    # Display Hints if requested
    q_hints = practice["hints"].get(idx, [])
    if q_hints:
        st.markdown("#### 💡 Hints")
        for h_idx, h_text in enumerate(q_hints, start=1):
            st.info(f"**Hint #{h_idx}:** {h_text}")

    # Display Evaluation Feedback if submitted
    ev = practice["evaluations"].get(idx)
    if ev:
        st.markdown("#### 📊 Evaluation Feedback")
        badge_color = {
            "Correct": "#22C55E",
            "Partially Correct": "#F59E0B",
            "Incorrect": "#EF4444",
        }.get(ev["result"], "#A78BFA")
        st.markdown(
            f"""
            <div class="mentor-card-3d" style="border-left: 4px solid {badge_color};">
                <h4 style="margin-top:0; color:{badge_color};">
                    {html.escape(ev['result'])} (+{ev['points']} points)
                </h4>
                <p style="color:#E2E8F0; margin-bottom:0.5rem;"><strong>Explanation:</strong> {html.escape(ev['explanation'])}</p>
                <p style="color:#CBD5E1; margin-bottom:0.45rem;"><strong>What You Did Correctly:</strong> {html.escape(ev['what_was_correct'])}</p>
                <p style="color:#CBD5E1; margin-bottom:0.45rem;"><strong>What Needs Improvement:</strong> {html.escape(ev['what_needs_improvement'])}</p>
                <p style="color:#A78BFA; margin-bottom:0.35rem;">
                    <strong>Time Complexity:</strong> {html.escape(ev['time_complexity'])} &nbsp;·&nbsp;
                    <strong>Space Complexity:</strong> {html.escape(ev['space_complexity'])}
                </p>
                <p style="color:#94A3B8; margin-bottom:0;"><strong>More Efficient Approach:</strong> {html.escape(ev['better_approach'])}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if ev.get("example_solution"):
            st.markdown("**Example Solution**")
            st.code(ev["example_solution"], language="python")


def render_generate_test_cases() -> None:
    """Render Generate Test Cases page with safe AST inspection and test suites."""
    render_page_header("Generate Test Cases")

    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        st.button(
            "Sample: Palindrome Checker",
            use_container_width=True,
            on_click=set_state_value,
            args=("tests_code_input", SAMPLE_TEST_SNIPPETS["Palindrome Checker"]),
        )
    with c2:
        st.button(
            "Sample: Average Calculator",
            use_container_width=True,
            on_click=set_state_value,
            args=("tests_code_input", SAMPLE_TEST_SNIPPETS["Average Calculator"]),
        )
    with c3:
        st.button(
            "Clear Function",
            use_container_width=True,
            on_click=set_state_value,
            args=("tests_code_input", ""),
        )

    code_input = st.text_area(
        "Paste Python Function to Test",
        key="tests_code_input",
        height=190,
        placeholder="def is_even(n):\n    return n % 2 == 0",
    )

    t1, t2 = st.columns(2, gap="medium")
    with t1:
        framework = st.selectbox("Test Style", ["pytest", "unittest", "Assert Statements"], key="tests_framework")
    with t2:
        difficulty = st.selectbox("Coverage Depth", DIFFICULTIES, index=1, key="tests_diff")

    if st.button("Generate Test Cases", type="primary", key="tests_submit"):
        valid, err_msg = validate_code_input(code_input, "a Python function")
        if not valid:
            st.error(err_msg)
        else:
            res = build_demo_test_cases(code_input, framework, difficulty)
            if res["syntax_err"] is not None:
                st.error(
                    f"SyntaxError on line {res['syntax_err'].lineno}: {res['syntax_err'].msg}. "
                    "Fix syntax in Find Bugs before generating test cases."
                )
            else:
                res["framework"] = framework
                st.session_state.results["tests"] = res
                record_history(
                    "Generate Test Cases",
                    difficulty,
                    code_input,
                    f"Generated {len(res['cases'])} {framework} test cases for `{res['fn_name']}`.",
                )

    res = st.session_state.results.get("tests")
    if res:
        st.markdown("---")
        render_sample_output_pill("Sample Test Suite")
        if not res["has_def"]:
            st.warning("No `def` function definition detected; generated a generic template.")
        st.caption(f"Target Function: `{res['fn_name']}` · Framework: `{res['framework']}`")

        for case in res["cases"]:
            st.markdown(
                f"""
                <div class="line-row-3d">
                    <div class="line-code">{html.escape(case['type'])}: {html.escape(case['input'])}</div>
                    <div class="line-desc">Expected: {html.escape(case['expected'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("**Test File Preview**")
        st.code(res["test_code"], language="python")


def render_learning_history() -> None:
    """Render session-based Learning History with full details and confirmed clear."""
    render_page_header("Learning History")
    st.info(
        "Session Learning History: Your explanations, bug checks, concept guides, and Practice Problems scores "
        "stay available while this Streamlit session is active (not stored in a permanent database)."
    )

    f_col1, f_col2, f_col3 = st.columns([2, 2, 1.1], gap="medium")
    with f_col1:
        feature_filter = st.selectbox(
            "Filter by Feature",
            [
                "All",
                "Explain Code",
                "Find Bugs",
                "Learn Concepts",
                "Practice Problems",
                "Improve Code",
                "Generate Test Cases",
            ],
            key="history_filter",
        )
    with f_col2:
        search_query = st.text_input(
            "Search Learning History",
            placeholder="Keyword in topic, code, or response...",
            key="history_search",
        )
    with f_col3:
        st.markdown("<div style='height: 1.7rem;'></div>", unsafe_allow_html=True)
        if st.button("Clear History", use_container_width=True, key="history_clear"):
            st.session_state.confirm_clear_history = True

    if st.session_state.get("confirm_clear_history"):
        st.warning("Are you sure you want to clear all learning history for this session? This cannot be undone.")
        c_yes, c_no, _ = st.columns([1.2, 1.0, 2.8], gap="small")
        with c_yes:
            if st.button("Yes, Clear History", type="primary", key="history_confirm_clear", use_container_width=True):
                st.session_state.history = []
                st.session_state.history_dedup_keys = set()
                st.session_state.confirm_clear_history = False
                st.success("Learning history cleared for this session.")
                st.rerun()
        with c_no:
            if st.button("Cancel", key="history_cancel_clear", use_container_width=True):
                st.session_state.confirm_clear_history = False
                st.rerun()

    entries = st.session_state.history
    if feature_filter != "All":
        entries = [e for e in entries if e["feature"] == feature_filter]
    if search_query.strip():
        q = search_query.strip().lower()
        entries = [
            e
            for e in entries
            if (
                q in e.get("user_input", "").lower()
                or q in e.get("ai_response", "").lower()
                or q in e["summary"].lower()
                or q in e["feature"].lower()
            )
        ]

    if not entries:
        st.markdown(
            """
            <div class="mentor-card-3d">
                <h4 style="margin-top: 0; color: #F8FAFC;">No Matching Learning History</h4>
                <p style="margin-bottom: 0; color: #94A3B8;">
                    Use Explain Code, Find Bugs, Learn Concepts, or Practice Problems to record your learning progress here.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        for entry in entries:
            with st.expander(
                f"#{entry['id']} · {entry['feature']} ({entry['difficulty']}) — {entry['timestamp']}"
            ):
                st.markdown(f"**Summary:** {entry['summary']}")
                st.markdown("**Your Input / Topic:**")
                st.code(entry.get("user_input", entry["input_preview"]), language="python")
                st.markdown("**AI Response / Evaluation:**")
                st.markdown(entry.get("ai_response", entry["summary"]))


# ---------------------------------------------------------------------------
# Sidebar & Main Entrypoint
# ---------------------------------------------------------------------------
def render_sidebar() -> str:
    """Render sidebar navigation synced with the top glassmorphic navbar."""
    with st.sidebar:
        st.markdown(
            """
            <div style="padding: 0.35rem 0 0.85rem 0;">
                <div style="font-size: 1.25rem; font-weight: 800; color: #F8FAFC;">
                    ⚡ AI Code Mentor
                </div>
                <div style="font-size: 0.82rem; color: #A78BFA;">
                    Python Learning Studio
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Navigation",
            PAGES,
            key="nav_radio",
            format_func=lambda p: f"{PAGE_META[p]['icon']}  {p}",
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.markdown(
            f"""
            <div class="mentor-card-3d" style="padding: 0.9rem 1rem; font-size: 0.84rem;">
                <div style="color: #F8FAFC; font-weight: 700; margin-bottom: 0.35rem;">
                    Workspace Overview
                </div>
                <div style="color: #CBD5E1;">• Active Tool: {html.escape(selected_page)}</div>
                <div style="color: #CBD5E1;">• Sessions Logged: {len(st.session_state.history)}</div>
                <div style="color: #A78BFA;">• Safe Static Inspection</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return selected_page


def main() -> None:
    """Application entrypoint."""
    st.set_page_config(
        page_title="AI Code Mentor",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    init_session_state()
    inject_custom_css()
    current_page = render_sidebar()
    render_top_navbar(current_page)

    page_handlers = {
        "Home": render_home,
        "Explain Code": render_explain_code,
        "Find Bugs": render_find_bugs,
        "Learn Concepts": render_learn_concepts,
        "Practice Problems": render_practice_problems,
        "Learning History": render_learning_history,
        "Improve Code": render_improve_code,
        "Generate Test Cases": render_generate_test_cases,
    }
    page_handlers[current_page]()


if __name__ == "__main__":
    main()
