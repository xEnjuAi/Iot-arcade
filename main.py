"""CV Arcade - run this file.   python main.py
Extra:  python main.py --make-qr    (just creates the QR quiz cards and exits)"""
import sys


def main():
    if "--make-qr" in sys.argv:
        import qr_cards
        print(f"Saved {qr_cards.generate_all()} QR cards in: {qr_cards.folder()}")
        return
    from app import App
    App().run()


if __name__ == "__main__":
    main()
