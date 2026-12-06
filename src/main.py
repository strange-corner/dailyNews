from viewmodel import AppViewModel
from view import AppView
import locale

locale.setlocale(locale.LC_TIME, "de_CH")

def main():
    vm = AppViewModel()
    view = AppView(vm)
    view.run()


if __name__ == "__main__":
    main()