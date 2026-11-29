"""Sign Language Detector Studio - entry point.

Run from the project folder:   python main.py
"""
from slds.windows.login_window import LoginWindow


def main():
    LoginWindow().mainloop()


if __name__ == "__main__":
    main()
