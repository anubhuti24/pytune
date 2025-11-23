# PyTune

PyTune is a Python-based audio analysis tool that detects and displays musical chords from WAV audio files. It provides a graphical user interface built with PyQt5 for visualizing waveforms and identifying chords in real-time during playback.

## Features

- **Waveform Visualization**: Interactive waveform display with zoom controls
- **Chord Detection**: Automatic chord identification from audio segments
- **Real-time Playback**: Play audio files and see chords update in real-time
- **Segment Analysis**: Select specific segments of audio for detailed chord analysis
- **Multiple Chord Suggestions**: Displays the most likely chord along with alternative possibilities

## Branch Information

**This branch (`refactor/chords-finder-pyqt5`) contains updates to deprecated libraries:**
- Updated from PyQt4 to PyQt5
- Updated Cython to version 3.2.1
- Updated NumPy and SciPy to latest compatible versions
- All dependencies have been modernized for Python 3.11.7

## Prerequisites

- **pyenv** (Python version manager)
- **Python 3.11.7**

## Installation & Setup

Follow these step-by-step instructions to set up PyTune:

### 1. Clone the Repository

```bash
git clone https://github.com/milanboers/pytune.git
```

### 2. Create Virtual Environment with pyenv

```bash
# Use pyenv to create a virtual environment of python 3.11.7
pyenv virtualenv 3.11.7 pytune-311
```

### 3. Activate Virtual Environment

```bash
cd ~/Desktop/pytune
pyenv local pytune-311
```

### 4. Upgrade pip and Install Dependencies

```bash
pip install --upgrade pip
pip install cython numpy scipy pyqt5
```

### 5. Verify Cython Installation

```bash
# Verify cpython is present
python -c "import Cython; print(Cython.__version__)"  # should give 3.2.1
```

### 6. Compile Cython Extensions

```bash
# Navigate to the pytune directory
cd ~/Desktop/pytune/pytune

# Update the import statements in the .pyx files and then compile
python setup.py build_ext --inplace
```

### 7. Run the Application

```bash
# Return to the project root
cd ~/Desktop/pytune
python chordfinder.py
```

## Usage

1. **Load Audio File**: Click the "Open" button to load a WAV format audio file
2. **Select Segment**: Click on the waveform to set a start point, then click again to set an end point
3. **View Chords**: The detected chord(s) will be displayed automatically for the selected segment
4. **Playback**: Use the Play button to play the audio file and see chords update in real-time during playback

## Important Notes

- **Audio Format**: The application requires audio files in **WAV format** (.wav)
- The application will automatically analyze the entire song in segments when a file is loaded
- Chord detection works best with clear, single-instrument recordings

## License

This project is licensed under the GNU General Public License v3.0. See the license header in the source files for details.

## Copyright

Copyright 2011-2012, Milan Boers

