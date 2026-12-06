from viewmodel import AppViewModel
from view import AppView


def main():
    vm = AppViewModel()
    view = AppView(vm)
    view.run()


if __name__ == "__main__":
    main()