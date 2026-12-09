"""Run the currency-selection, analysis, and results GUIs."""

import runpy
from pathlib import Path

import matplotlib.pyplot as plt


plt.rcParams["figure.figsize"] = (12, 12)


def main():
    import gui_1

    if not gui_1.selectedImage:
        return

    print("Image selected:", gui_1.selectedImage)
    print("Path:", gui_1.path)
    print("Currency type:", gui_1.option)

    if gui_1.option == 1:
        testing_script = Path(__file__).with_name("500_Testing.py")
        testing_namespace = runpy.run_path(
            str(testing_script), init_globals={"path": gui_1.path}
        )
        result_list = testing_namespace["result_list"]
    elif gui_1.option == 2:
        raise FileNotFoundError(
            "The 2000_Testing.py analysis script is not present in this repository."
        )
    else:
        raise ValueError("Unsupported currency denomination: {}".format(gui_1.option))

    for result in result_list:
        if result[0] is not None:
            plt.imshow(result[0])
            plt.show()

    from gui_2 import show_results

    show_results(result_list, gui_1.path)


if __name__ == "__main__":
    main()

