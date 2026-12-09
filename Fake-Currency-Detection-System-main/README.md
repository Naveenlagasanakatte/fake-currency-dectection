# Fake-Currency-Detection-System

Detects Counterfeit Indian Currency using Image Processing Techniques

## 	Overview
The aim of this project is to test the authenticity of Indian currency notes by preparing a system which takes the image of currency bill as input and gives the ﬁnal result by applying various image processing and computer vision techniques and algorithms. 
This project uses plain Python scripts (`.py`); the Jupyter notebook files have been removed. **OpenCV** is used for image processing and **Tkinter** is used for the GUI.

## Libraries and Tools
1. OpenCV
2. Tkinter
3. Numpy
4. Matplotlib

## Dataset
This project is intended for Indian currency notes of denominations 500 and 2000. The available Python analysis currently supports 500-denomination notes; 2000-denomination analysis is not included. The dataset used for this purpose is included in this repository and has been custom-built by collecting necessary images from various sources. Refer to the project report for more information.

## Structure
1. **Dataset:** Contains all necessary images. This directory also contains images of real 500 and 2000 rupee notes which you can use to test the system. Read the report to know more about structure of dataset.
2. **Fake Notes:** Contains images of fake 500 and 2000 rupee notes. You can use these images to test the system if you want.
3. **500_Testing.py:** Processes an input image of a 500 denomination currency bill.
4. **controller.py:** Runs the application workflow and displays the output.
5. **gui_1.py:** Provides the GUI for selecting the image and denomination.
6. **gui_2.py:** Displays the analysis results.
7. **FAKE_CURRENCY_DETECTOR_REPORT:** Report of this project. This file contains the complete information of the project. Refer to this report file for methodology, snapshots, results and other details regarding this project.

## Working

1. Install the required Python packages:

```powershell
python -m pip install opencv-python numpy matplotlib scikit-image Pillow
```

2. From the project root, run:

```powershell
cd .\Project_files
python controller.py
```

3. This opens a GUI window:
	- Click 'Select An Image'. 
	- Browse the input image of the currency note that you want to authenticate. Sample images of currency notes (both real and fake) are already present in the dataset. You can select an image from there too. 
	- Choose the denomination of the currency note.
	- Click 'Submit' button
4. Select 'Click To Continue' in the processing window and wait for the analysis to finish.
5. The results appear in another GUI window, showing:
	- Input image
	- Result statement (Number of features that are authentic)
	- Image of each feature of input currency note
	- Average and Maximum Similarity score (SSIM score) of each feature
	- Status of each feature (Pass/ Fail)

## That's all
That's all about this project, folks!
