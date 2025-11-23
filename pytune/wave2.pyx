# -*- coding: utf-8 -*-

import numpy
import struct
import wave
import os

# -------------------------
# Python 3 / Cython Fixes
# -------------------------
# - Remove "str filename" (Python2 syntax)
# - Ensure filename is always unicode str
# - wave.readframes() returns bytes, not str
# - struct.unpack_from requires bytes
# - Cython requires integer division //

class Wave(object):
    """
    Abstraction of a wave file
    """
    def __init__(self, data, sampleRate, *args, **kwargs):
        super(Wave, self).__init__(*args, **kwargs)
        self.data = data
        self.sampleRate = sampleRate


def getFromFile(filename):
    """
    Constructs a wave object from filename.
    Supports 8/16/24/32-bit PCM + float WAV.
    """

    if isinstance(filename, bytes):
        filename = filename.decode("utf-8")

    filename = str(filename)

    if not os.path.isfile(filename):
        raise FileNotFoundError(f"File not found: {filename}")

    w = wave.open(filename, 'rb')
    (nchannels, sampwidth, framerate, nframes, comptype, compname) = w.getparams()

    wave_bytes = w.readframes(nframes)

    # ----------------------------
    # Decode by sample width
    # ----------------------------
    if sampwidth == 1:
        # 8-bit unsigned PCM → convert to signed
        fmt = "%dB" % (nframes * nchannels)
        raw = struct.unpack(fmt, wave_bytes)
        # convert unsigned → signed range (-128..127)
        data = [x - 128 for x in raw]

    elif sampwidth == 2:
        # 16-bit PCM
        fmt = "%dh" % (nframes * nchannels)
        data = struct.unpack(fmt, wave_bytes)

    elif sampwidth == 3:
        # 24-bit PCM → manual decode
        data = []
        for i in range(0, len(wave_bytes), 3):
            sample_bytes = wave_bytes[i:i+3]
            val = int.from_bytes(sample_bytes, byteorder='little', signed=True)
            data.append(val)

    elif sampwidth == 4:
        # 32-bit PCM OR float32 WAV
        # Try float32 first
        try:
            fmt = "%df" % (nframes * nchannels)
            data = struct.unpack(fmt, wave_bytes)
        except:
            # fallback: 32-bit signed PCM
            fmt = "%di" % (nframes * nchannels)
            data = struct.unpack(fmt, wave_bytes)

    else:
        raise ValueError(f"Unsupported sample width: {sampwidth}")

    # If multi-channel, convert to mono by averaging
    if nchannels > 1:
        mono = []
        for i in range(0, len(data), nchannels):
            chunk = data[i:i + nchannels]
            mono.append(sum(chunk) / len(chunk))
        data = mono

    return Wave(data, framerate)

