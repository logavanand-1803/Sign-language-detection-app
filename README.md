# Sign-language-detection-app
A Python-based desktop application that uses MediaPipe and Machine Learning to recognize static sign language gestures in real time through a webcam.
# Sign Language Detector Studio 🤟

## About This Project

Sign Language Detector Studio is a Python-based desktop application that uses Computer Vision and Machine Learning to recognize static sign language gestures in real time through a webcam.

The application allows administrators to create sign classes, collect training images, process hand landmarks, train machine learning models, and perform live gesture detection.

It also provides a user interface for learners to practise and recognize supported sign language gestures.

## Key Features

- User registration and login
- Admin and user dashboards
- Create and manage sign classes
- Capture gesture images using a webcam
- Upload existing gesture images
- Extract hand landmarks using MediaPipe
- Create datasets for model training
- Train a Random Forest classifier
- Display model training accuracy
- Real-time sign detection
- Learning content and reference images
- User feedback and messaging
- Camera and application settings

## Technologies Used

- Python
- Tkinter
- OpenCV
- MediaPipe
- NumPy
- Scikit-learn
- Pillow
- Random Forest Classifier

## How It Works

1. Capture sign language gesture images using a webcam.
2. MediaPipe detects 21 landmarks for each hand.
3. Extract hand landmark coordinates as numerical features.
4. Create a dataset using the extracted features.
5. Train a Random Forest machine learning model.
6. Use the trained model to recognize gestures in real time.

## Project Limitations

- Currently supports static hand gestures only.
- Dynamic gestures involving hand movement are not supported.
- Recognition accuracy depends on image quality, lighting and hand positioning.
- Some authentication and security features need improvement.

## Installation

See the setup instructions below.

## Known Issues

Please check [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for documented bugs, security concerns and current limitations.

## Contributions

Contributions, bug reports and feature suggestions are welcome.

## License

License information will be added after selecting the project license.
