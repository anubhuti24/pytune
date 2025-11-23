#! /usr/bin/env python
# -*- coding: utf-8 -*-

#	Copyright 2011-2012, Milan Boers
#
#	This file is part of PyTune.
#
#	PyTune is free software: you can redistribute it and/or modify
#	it under the terms of the GNU General Public License as published by
#	the Free Software Foundation, either version 3 of the License, or
#	(at your option) any later version.
#
#	PyTune is distributed in the hope that it will be useful,
#	but WITHOUT ANY WARRANTY; without even the implied warranty of
#	MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#	GNU General Public License for more details.
#
#	You should have received a copy of the GNU General Public License
#	along with PyTune.  If not, see <http://www.gnu.org/licenses/>.

import sys
import os
import threading
import queue

from PyQt5 import QtCore, QtGui, QtWidgets, QtMultimedia
from pytune import wave2, freqset, noteset, scalefinder, functions

Queue = queue.Queue()

class ResultTypes:
	CHORDS=1

class WavePlotterScene(QtWidgets.QGraphicsScene):
	clicked = QtCore.pyqtSignal(float)
	def __init__(self, *args, **kwargs):
		super(WavePlotterScene, self).__init__(*args, **kwargs)
		
	def mouseReleaseEvent(self, me):
		# Handle clicks on both items and scene background
		# Get the scene position for the click
		scene_pos = me.scenePos()
		self.clicked.emit(scene_pos.x())
		super(WavePlotterScene, self).mouseReleaseEvent(me)

class WavePlotter(QtWidgets.QGraphicsView):
	selected = QtCore.pyqtSignal(int, int)
	markerUpdated = QtCore.pyqtSignal(list)  # Signal to notify when markers change
	def __init__(self, *args, **kwargs):
		super(WavePlotter, self).__init__(*args, **kwargs)
		
		self._wave = None
		self._resolution = 3000
		
		self.markers = []
		self.scene = None
		self.pixmapItem = None
		
		self.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
	
	def resizeEvent(self, e):
		self.paint()
	
	def paint(self):
		if self._wave != None:
			# Create scene only once, reuse it
			if self.scene is None:
				self.scene = WavePlotterScene()
				# Connect both scene clicks (background) and pixmap clicks
				self.scene.clicked.connect(self._sceneClicked)
				self.setScene(self.scene)
			
			width = len(self._wave.data) / self._resolution
			height = self.height()
			self.setSceneRect(0, 0, float(width), float(height))
			
			pixmap = QtGui.QPixmap(int(width), int(height))
			pixmap.fill(QtCore.Qt.white)
			painter = QtGui.QPainter(pixmap)
			
			maxs = self._wave.sampleRate / 2 * 1.1
			halfheight = self.height() / 2.0
			multiplier = (1.0 / maxs) * halfheight
			
			x = 0
			y = halfheight
			
			# Draw waveform
			for i in range(0, len(self._wave.data), self._resolution):
				frag = self._wave.data[i] * multiplier + halfheight

				x_int = int(x)
				y_int = int(y)
				x2_int = int(x + 1)
				y2_int = int(frag)

				painter.drawLine(x_int, y_int, x2_int, y2_int)

				y = frag
				x += 1

			
			# Draw selected region highlight
			if len(self.markers) == 2:
				start_x = int(min(self.markers[0], self.markers[1]) / self._resolution)
				end_x = int(max(self.markers[0], self.markers[1]) / self._resolution)
				# Draw semi-transparent highlight rectangle
				highlight_brush = QtGui.QBrush(QtGui.QColor(255, 255, 0, 50))  # Yellow, semi-transparent
				painter.fillRect(start_x, 0, end_x - start_x, self.height(), highlight_brush)
			
			# Draw markers
			painter.setPen(QtGui.QPen(QtGui.QColor(255, 0, 0), 2))
			for marker in self.markers:
				x = int(marker / self._resolution)
				painter.drawLine(x, 0, x, self.height())

			painter.setPen(QtGui.QColor(0, 0, 0))
			
			painter.end()
			
			# Update or add pixmap item
			if self.pixmapItem is None:
				self.pixmapItem = QtWidgets.QGraphicsPixmapItem(pixmap)
				# Make pixmap item accept mouse events
				self.pixmapItem.setAcceptedMouseButtons(QtCore.Qt.LeftButton | QtCore.Qt.RightButton)
				self.scene.addItem(self.pixmapItem)
			else:
				self.pixmapItem.setPixmap(pixmap)
	
	def _sceneClicked(self, x):
		# x is in scene coordinates (pixels), convert to sample index
		sample_index = int(x * self._resolution)
		# Clamp to valid range
		if self._wave is not None:
			sample_index = max(0, min(sample_index, len(self._wave.data) - 1))
		
		if len(self.markers) > 1:
			self.markers = []
		self.markers.append(sample_index)
		self.paint()
		
		# Notify that markers were updated
		self.markerUpdated.emit(self.markers)
		
		if len(self.markers) > 1:
			if self.markers[0] > self.markers[1]:
				self.selected.emit(self.markers[1], self.markers[0])
			else:
				self.selected.emit(self.markers[0], self.markers[1])
	
	def zoomOut(self):
		self._resolution = int(self._resolution * 1.5)
		self.paint()
	
	def zoomIn(self):
		self._resolution = int(self._resolution / 1.5)
		self.paint()
	
	def setWave(self, wave):
		self._wave = wave
		self.markers = []
		self.scene = None  # Reset scene so it gets recreated
		self.pixmapItem = None
		self.paint()
		# Notify that markers were cleared
		self.markerUpdated.emit(self.markers)

class WavePlotterWidget(QtWidgets.QWidget):
	selected = QtCore.pyqtSignal(int, int)
	def __init__(self, *args, **kwargs):
		super(WavePlotterWidget, self).__init__(*args, **kwargs)
		
		layout = QtWidgets.QHBoxLayout()
		
		self.plotter = WavePlotter()
		self.plotter.selected.connect(self.selected.emit)
		
		layout.addWidget(self.plotter)
		
		buttonsLayout = QtWidgets.QVBoxLayout()
		
		zoomInButton = QtWidgets.QPushButton("+")
		zoomInButton.clicked.connect(lambda : self.plotter.zoomIn())
		buttonsLayout.addWidget(zoomInButton)
		zoomOutButton = QtWidgets.QPushButton("-")
		zoomOutButton.clicked.connect(lambda : self.plotter.zoomOut())
		buttonsLayout.addWidget(zoomOutButton)
		layout.addLayout(buttonsLayout)
		
		self.setLayout(layout)

class ChordOutputWidget(QtWidgets.QWidget):
	def __init__(self, chords, *args, **kwargs):
		super(ChordOutputWidget, self).__init__(*args, **kwargs)
		
		layout = QtWidgets.QVBoxLayout()
		
		# Main chord display (large)
		mainChordLayout = QtWidgets.QHBoxLayout()
		chord_name = chords[-1][0] if len(chords) > 0 else "N/A"
		self.mainChordLabel = QtWidgets.QLabel(chord_name)
		self.mainChordLabel.setStyleSheet("font-size: 48px; font-weight: bold; color: #0066cc; padding: 10px;")
		mainChordLayout.addWidget(self.mainChordLabel)
		mainChordLayout.addStretch()
		layout.addLayout(mainChordLayout)
		
		# Alternative chords (smaller)
		altLayout = QtWidgets.QHBoxLayout()
		if len(chords) > 1:
			secondLabel = QtWidgets.QLabel(chords[-2][0])
			secondLabel.setStyleSheet("font-size: 18px; color: #666666;")
			altLayout.addWidget(secondLabel)
		if len(chords) > 2:
			thirdLabel = QtWidgets.QLabel(chords[-3][0])
			thirdLabel.setStyleSheet("font-size: 18px; color: #666666;")
			altLayout.addWidget(thirdLabel)
		altLayout.addStretch()
		layout.addLayout(altLayout)
		
		self.setLayout(layout)
	
	def updateChord(self, chord_name):
		"""Update the main chord display"""
		self.mainChordLabel.setText(chord_name)

class ResultsWidget(QtWidgets.QWidget):
	def __init__(self, *args, **kwargs):
		super(ResultsWidget, self).__init__(*args, **kwargs)
		
		self.currentWidget = None
		self.layout = QtWidgets.QHBoxLayout()
		self.setLayout(self.layout)
	
	def showResult(self, resultType, result):
		if self.currentWidget != None:
			self.layout.removeWidget(self.currentWidget)
			self.currentWidget.setParent(None)
		if resultType == ResultTypes.CHORDS:
			self.currentWidget = ChordOutputWidget(result)
			self.layout.addWidget(self.currentWidget)

class CentralWidget(QtWidgets.QWidget):
	# resulttype, result
	updateResult = QtCore.pyqtSignal(int, list)
	updateProgress = QtCore.pyqtSignal(int)
	updateProgressText = QtCore.pyqtSignal(str)
	def __init__(self, *args, **kwargs):
		super(CentralWidget, self).__init__(*args, **kwargs)
		
		self.wave = None
		self.waveFilename = None
		self.chordTimeline = []  # List of (time_start, time_end, chords) tuples
		self.mediaPlayer = None
		self.playbackTimer = QtCore.QTimer()
		self.playbackTimer.timeout.connect(self._updatePlaybackChord)
		
		self._setupUI()
		
		# Connect signals
		self.updateProgressText.connect(self.progressLabel.setText)
		self.updateProgress.connect(self.progressBar.setValue)
		self.updateResult.connect(self._updateResult)
	
	def _setupUI(self):
		layout = QtWidgets.QVBoxLayout()
		
		self.loadedLabel = QtWidgets.QLabel("Click the Open button to load a file.")
		layout.addWidget(self.loadedLabel)
		
		openButton = QtWidgets.QPushButton("Open...")
		openButton.clicked.connect(self._openWave)
		layout.addWidget(openButton)
		
		instructionLabel = QtWidgets.QLabel("Click on the waveform to select start point, then click again to select end point. The chord will be calculated automatically.")
		instructionLabel.setWordWrap(True)
		layout.addWidget(instructionLabel)
		
		# Selection info label
		self.selectionLabel = QtWidgets.QLabel("No selection")
		self.selectionLabel.setStyleSheet("font-weight: bold; color: blue; padding: 5px;")
		layout.addWidget(self.selectionLabel)
		
		# Playback controls
		playbackLayout = QtWidgets.QHBoxLayout()
		self.playButton = QtWidgets.QPushButton("▶ Play")
		self.playButton.clicked.connect(self._togglePlayback)
		playbackLayout.addWidget(self.playButton)
		
		self.stopButton = QtWidgets.QPushButton("⏹ Stop")
		self.stopButton.clicked.connect(self._stopPlayback)
		playbackLayout.addWidget(self.stopButton)
		
		self.currentTimeLabel = QtWidgets.QLabel("00:00.00")
		self.currentTimeLabel.setStyleSheet("font-weight: bold; padding: 5px;")
		playbackLayout.addWidget(self.currentTimeLabel)
		
		playbackLayout.addStretch()
		layout.addLayout(playbackLayout)
		
		self.wavePlotterWidget = WavePlotterWidget()
		self.wavePlotterWidget.selected.connect(self._selected)
		self.wavePlotterWidget.plotter.markerUpdated.connect(self._updateSelectionLabel)
		layout.addWidget(self.wavePlotterWidget)
		
		self.outputWidget = ResultsWidget()
		layout.addWidget(self.outputWidget)
		
		self.progressLabel = QtWidgets.QLabel()
		layout.addWidget(self.progressLabel)
		
		self.progressBar = QtWidgets.QProgressBar()
		self.progressBar.setMinimum(0)
		self.progressBar.setMaximum(100)
		layout.addWidget(self.progressBar)
		
		self.setLayout(layout)
	
	def _updateResult(self, resultType, result):
		self.outputWidget.showResult(resultType, result)
	
	def _updateSelectionLabel(self, markers):
		"""Update the selection label based on current markers"""
		if not hasattr(self, 'wave') or self.wave is None:
			return
		
		if len(markers) == 0:
			self.selectionLabel.setText("No selection - Click to set start point")
		elif len(markers) == 1:
			time_start = markers[0] / self.wave.sampleRate
			def format_time(seconds):
				mins = int(seconds // 60)
				secs = seconds % 60
				return f"{mins:02d}:{secs:05.2f}"
			self.selectionLabel.setText(f"Start point: {format_time(time_start)} - Click again to set end point")
		elif len(markers) == 2:
			time_start = min(markers[0], markers[1]) / self.wave.sampleRate
			time_end = max(markers[0], markers[1]) / self.wave.sampleRate
			duration = time_end - time_start
			def format_time(seconds):
				mins = int(seconds // 60)
				secs = seconds % 60
				return f"{mins:02d}:{secs:05.2f}"
			selection_text = f"Selected: {format_time(time_start)} to {format_time(time_end)} (Duration: {format_time(duration)})"
			self.selectionLabel.setText(selection_text)
	
	# def _openWave(self):
	# 	filename = str(QtWidgets.QFileDialog.getOpenFileName(self, "Open wave file..."))
	# 	if filename != "":
	# 		self.wave = wave2.getFromFile(filename)
	# 		self.loadedLabel.setText(os.path.basename(filename))
	# 		self.wavePlotterWidget.plotter.setWave(self.wave)
	def _openWave(self):
		filename, _ = QtWidgets.QFileDialog.getOpenFileName(
			self,
			"Open wave file...",
			"",
			"WAV Files (*.wav);;All Files (*)"
		)

		if not filename:
			return

		print("DEBUG Selected file:", filename)  # Should print: /home/.../file.wav

		self.wave = wave2.getFromFile(filename)
		self.waveFilename = filename
		self.loadedLabel.setText(os.path.basename(filename))
		self.wavePlotterWidget.plotter.setWave(self.wave)
		
		# Setup media player for playback
		self._setupMediaPlayer()
		
		# Automatically analyze the entire song in segments
		self._analyzeEntireSong()

	
	def _calcChordThread(self, begin, end):
		if not hasattr(self, 'wave') or self.wave is None:
			return
		# Ensure begin and end are within bounds
		begin = max(0, min(begin, len(self.wave.data)))
		end = max(0, min(end, len(self.wave.data)))
		if begin >= end:
			return
		self.updateProgressText.emit("Opening wave...")
		wave = wave2.Wave(self.wave.data[begin:end], self.wave.sampleRate)
		
		self.updateProgressText.emit("Analyzing frequencies...")
		freqs = freqset.fromWave(wave)
		self.updateProgress.emit(40)
		
		self.updateProgressText.emit("Grouping into notes...")
		notes = noteset.fromFreqSet(freqs)
		self.updateProgress.emit(80)
		
		self.updateProgressText.emit("Finding chords...")
		chords = scalefinder.findTriad(notes)
		self.updateProgress.emit(85)
		
		self.updateProgressText.emit("Correcting weights...")
		chords = functions.makeWeightsCorrect(chords)
		self.updateProgress.emit(90)
		
		self.updateProgressText.emit("Sorting to likeliness...")
		chords = sorted(chords, key=lambda x: x[1])
		
		self.updateProgress.emit(0)
		self.updateProgressText.emit("")
		
		self.updateResult.emit(ResultTypes.CHORDS, chords)
	
	def _selected(self, begin, end):
		if not hasattr(self, 'wave') or self.wave is None:
			return
		
		# Update selection info label
		time_start = begin / self.wave.sampleRate
		time_end = end / self.wave.sampleRate
		duration = time_end - time_start
		
		# Format time as MM:SS.mmm
		def format_time(seconds):
			mins = int(seconds // 60)
			secs = seconds % 60
			return f"{mins:02d}:{secs:05.2f}"
		
		selection_text = f"Selected: {format_time(time_start)} to {format_time(time_end)} (Duration: {format_time(duration)})"
		self.selectionLabel.setText(selection_text)
		
		t = threading.Thread(target=self._calcChordThread, args=(begin, end,))
		t.start()
	
	def _setupMediaPlayer(self):
		"""Setup QMediaPlayer for audio playback"""
		if self.waveFilename is None:
			return
		
		# Use QMediaPlayer for WAV playback
		url = QtCore.QUrl.fromLocalFile(self.waveFilename)
		content = QtMultimedia.QMediaContent(url)
		
		if self.mediaPlayer is None:
			self.mediaPlayer = QtMultimedia.QMediaPlayer()
			self.mediaPlayer.stateChanged.connect(self._onPlayerStateChanged)
		
		self.mediaPlayer.setMedia(content)
	
	def _analyzeEntireSong(self):
		"""Analyze the entire song in segments for real-time chord display"""
		if not hasattr(self, 'wave') or self.wave is None:
			return
		
		self.updateProgressText.emit("Analyzing entire song for playback...")
		self.chordTimeline = []
		
		# Start analysis in background thread
		t = threading.Thread(target=self._analyzeEntireSongThread)
		t.start()
	
	def _analyzeEntireSongThread(self):
		"""Thread function to analyze entire song"""
		if not hasattr(self, 'wave') or self.wave is None:
			return
		
		# Configuration: segment duration in seconds
		segment_duration = 2.0  # 2 seconds per segment for smoother updates
		
		# Calculate segment size in samples
		segment_size = int(segment_duration * self.wave.sampleRate)
		total_samples = len(self.wave.data)
		num_segments = (total_samples + segment_size - 1) // segment_size
		
		self.updateProgressText.emit(f"Analyzing {num_segments} segments for playback...")
		
		timeline = []
		for i in range(num_segments):
			begin = i * segment_size
			end = min((i + 1) * segment_size, total_samples)
			
			if begin >= end:
				continue
			
			# Calculate time in seconds
			time_start = begin / self.wave.sampleRate
			time_end = end / self.wave.sampleRate
			
			# Update progress
			progress = int((i + 1) / num_segments * 100)
			self.updateProgress.emit(progress)
			self.updateProgressText.emit(f"Analyzing segment {i+1}/{num_segments}...")
			
			# Calculate chord for this section
			try:
				wave_segment = wave2.Wave(self.wave.data[begin:end], self.wave.sampleRate)
				
				freqs = freqset.fromWave(wave_segment)
				notes = noteset.fromFreqSet(freqs)
				chords = scalefinder.findTriad(notes)
				chords = functions.makeWeightsCorrect(chords)
				chords = sorted(chords, key=lambda x: x[1])
				
				# Store in timeline
				if len(chords) > 0:
					timeline.append((time_start, time_end, chords))
			except Exception as e:
				print(f"Error analyzing segment {i+1}: {e}")
				continue
		
		# Update chord timeline
		self.chordTimeline = timeline
		self.updateProgress.emit(100)
		self.updateProgressText.emit(f"Analysis complete! Ready for playback.")
	
	def _togglePlayback(self):
		"""Toggle play/pause"""
		if self.mediaPlayer is None:
			return
		
		if self.mediaPlayer.state() == QtMultimedia.QMediaPlayer.PlayingState:
			self.mediaPlayer.pause()
			self.playButton.setText("▶ Play")
			self.playbackTimer.stop()
		else:
			self.mediaPlayer.play()
			self.playButton.setText("⏸ Pause")
			self.playbackTimer.start(100)  # Update every 100ms
	
	def _stopPlayback(self):
		"""Stop playback"""
		if self.mediaPlayer is None:
			return
		
		self.mediaPlayer.stop()
		self.playButton.setText("▶ Play")
		self.playbackTimer.stop()
		self.currentTimeLabel.setText("00:00.00")
		
		# Clear chord display
		if hasattr(self.outputWidget, 'currentWidget') and self.outputWidget.currentWidget is not None:
			if hasattr(self.outputWidget.currentWidget, 'updateChord'):
				self.outputWidget.currentWidget.updateChord("--")
	
	def _onPlayerStateChanged(self, state):
		"""Handle player state changes"""
		if state == QtMultimedia.QMediaPlayer.StoppedState:
			self.playButton.setText("▶ Play")
			self.playbackTimer.stop()
			self.currentTimeLabel.setText("00:00.00")
	
	def _updatePlaybackChord(self):
		"""Update chord display based on current playback position"""
		if self.mediaPlayer is None or self.mediaPlayer.state() != QtMultimedia.QMediaPlayer.PlayingState:
			return
		
		# Get current position in milliseconds, convert to seconds
		position_ms = self.mediaPlayer.position()
		position_sec = position_ms / 1000.0
		
		# Update time label
		def format_time(seconds):
			mins = int(seconds // 60)
			secs = seconds % 60
			return f"{mins:02d}:{secs:05.2f}"
		
		self.currentTimeLabel.setText(format_time(position_sec))
		
		# Find chord for current time
		current_chord = "--"
		for time_start, time_end, chords in self.chordTimeline:
			if time_start <= position_sec < time_end:
				if len(chords) > 0:
					current_chord = chords[-1][0]  # Most likely chord
				break
		
		# Update chord display
		if hasattr(self.outputWidget, 'currentWidget') and self.outputWidget.currentWidget is not None:
			if hasattr(self.outputWidget.currentWidget, 'updateChord'):
				self.outputWidget.currentWidget.updateChord(current_chord)
		else:
			# Create a new chord display widget if it doesn't exist
			if len(self.chordTimeline) > 0 and len(self.chordTimeline[0][2]) > 0:
				chords = self.chordTimeline[0][2]
				self.outputWidget.showResult(ResultTypes.CHORDS, chords)
				if hasattr(self.outputWidget.currentWidget, 'updateChord'):
					self.outputWidget.currentWidget.updateChord(current_chord)

class MainWindow(QtWidgets.QMainWindow):
	def __init__(self, *args, **kwargs):
		super(MainWindow, self).__init__(*args, **kwargs)
		
		self.setCentralWidget(CentralWidget())
		
		self.show()

if __name__ == '__main__':
	app = QtWidgets.QApplication(sys.argv)
	ex = MainWindow()
	sys.exit(app.exec_())