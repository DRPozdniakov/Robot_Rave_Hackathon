const EventEmitter = require('events');
const fs = require('fs');

class AudioPatternDetector extends EventEmitter {
  constructor() {
    super();
    this.sampleRate = 44100;
    this.analyzing = false;
    
    // Real-time onset detection state
    this.prevSpectrum = null;
    this.onsetHistory = [];
    this.energyHistory = [];
    this.lastBeatTime = 0;
    this.minBeatInterval = 0.02; // 20ms minimum between beats (allows up to 50 beats/sec!)
    this.globalStartTime = null;
  }

  /**
   * Real-time onset detection using spectral flux
   */
  detectOnsetRealTime(samples) {
    const now = Date.now();
    if (!this.globalStartTime) {
      this.globalStartTime = now;
    }

    // Calculate RMS energy (noise gate)
    const rms = Math.sqrt(samples.reduce((sum, s) => sum + s * s, 0) / samples.length);
    const energyThreshold = 0.005; // Minimum energy to even consider (filters silence)

    if (rms < energyThreshold) {
      // Too quiet, skip processing
      return;
    }

    // Calculate spectrum magnitude (simplified FFT alternative)
    const spectrum = this.calculateSpectrum(samples);

    // Calculate spectral flux (difference from previous spectrum)
    if (this.prevSpectrum) {
      let flux = 0;
      for (let i = 0; i < spectrum.length; i++) {
        const diff = spectrum[i] - this.prevSpectrum[i];
        flux += diff > 0 ? diff : 0; // Only positive changes (energy increases)
      }
      
      // Normalize flux
      flux = flux / spectrum.length;
      
      // Keep history for adaptive thresholding
      this.onsetHistory.push(flux);
      this.energyHistory.push(rms);
      if (this.onsetHistory.length > 20) { // ~0.5 seconds of history (reduced from 1 second)
        this.onsetHistory.shift();
        this.energyHistory.shift();
      }
      
      // Adaptive threshold with quick startup
      let dynamicThreshold;
      if (this.onsetHistory.length < 3) {
        // Not enough history yet - use simple threshold for immediate response
        dynamicThreshold = 0.0015; // Even lower threshold for instant startup
      } else {
        const meanFlux = this.onsetHistory.reduce((a, b) => a + b, 0) / this.onsetHistory.length;
        const stdFlux = Math.sqrt(
          this.onsetHistory.reduce((a, b) => a + Math.pow(b - meanFlux, 2), 0) / this.onsetHistory.length
        );
        dynamicThreshold = meanFlux + stdFlux * 1.3; // 1.3 standard deviations (more sensitive)
      }
      
      // Detect onset (beat)
      const timeSinceLastBeat = (now - this.lastBeatTime) / 1000;
      if (flux > dynamicThreshold && 
          flux > 0.0001 && // Lower absolute minimum for better sensitivity
          rms > energyThreshold * 1.5 && // Lower energy requirement
          timeSinceLastBeat >= this.minBeatInterval) {
        
        const globalTime = (now - this.globalStartTime) / 1000;
        this.lastBeatTime = now;
        
        this.emit('beat', {
          time: globalTime,
          energy: rms,
          flux: flux,
          timestamp: now
        });
        
        // Emit kick if energy is concentrated in low frequencies
        if (this.isLowFrequencyOnset(samples)) {
          this.emit('kick', {
            time: globalTime,
            intensity: rms,
            timestamp: now
          });
        }
      }
    }
    
    this.prevSpectrum = spectrum;
  }

  /**
   * Calculate spectrum magnitude (simple frequency bands)
   */
  calculateSpectrum(samples) {
    const numBands = 32;
    const spectrum = new Array(numBands).fill(0);
    const bandSize = Math.floor(samples.length / numBands);
    
    for (let band = 0; band < numBands; band++) {
      let sum = 0;
      const start = band * bandSize;
      const end = Math.min(start + bandSize, samples.length);
      
      for (let i = start; i < end; i++) {
        sum += Math.abs(samples[i]);
      }
      spectrum[band] = sum / bandSize;
    }
    
    return spectrum;
  }

  /**
   * Check if onset is low-frequency (kick drum)
   */
  isLowFrequencyOnset(samples) {
    // Apply simple low-pass and check energy
    const filtered = this.lowPassFilter(samples, 150, this.sampleRate);
    const lowEnergy = filtered.reduce((sum, s) => sum + s * s, 0) / filtered.length;
    const totalEnergy = samples.reduce((sum, s) => sum + s * s, 0) / samples.length;
    return lowEnergy > totalEnergy * 0.4; // Low freq has >40% of energy
  }

  /**
   * Analyze audio buffer (legacy interface)
   */
  analyzeBuffer(audioBuffer) {
    const samples = this.normalizeAudioData(audioBuffer);
    
    // Process in smaller chunks for lower latency real-time onset detection
    const chunkSize = 512; // ~11.6ms at 44.1kHz (reduced from 1024 for faster response)
    for (let i = 0; i < samples.length; i += chunkSize) {
      const chunk = samples.slice(i, Math.min(i + chunkSize, samples.length));
      if (chunk.length >= 256) { // Minimum size for processing (reduced from 512)
        this.detectOnsetRealTime(chunk);
      }
    }
  }

  /**
   * Stream audio file and analyze in chunks
   */
  streamAudio(filePath, chunkSize = 4096) {
    this.analyzing = true;
    const fileBuffer = fs.readFileSync(filePath);
    
    // Parse WAV header (simplified)
    const dataOffset = this.findWavDataOffset(fileBuffer);
    const audioData = fileBuffer.slice(dataOffset);
    
    this.emit('stream-start', { file: filePath });

    // Analyze the complete buffer
    this.analyzeBuffer(audioData);
    
    this.analyzing = false;
    this.emit('stream-end', { file: filePath });
  }

  /**
   * Stream from microphone and analyze in real-time
   */
  streamFromMicrophone(duration = 10) {
    try {
      const record = require('node-record-lpcm16');
      
      this.analyzing = true;
      let totalDuration = 0;
      this.globalStartTime = Date.now();
      
      this.emit('mic-start', { duration });

      const mic = record.record({
        sampleRate: this.sampleRate,
        channels: 1,
        threshold: 0,
        silence: '10.0',
        recorder: 'sox',
        device: 'waveaudio'
      });

      // Handle errors from the recording process itself
      if (mic && mic.process) {
        mic.process.on('error', (err) => {
          const errorMessage = err && err.message ? err.message : 'Unknown error occurred';
          this.emit('error', { message: errorMessage, error: err });
        });
      }

      // Process audio immediately as it arrives
      mic.stream().on('data', (chunk) => {
        // Convert buffer to samples immediately
        const samples = this.normalizeAudioData(chunk);
        totalDuration += samples.length / this.sampleRate;
        
        // Process in real-time with smaller chunks for lower latency
        const chunkSize = 512;
        for (let i = 0; i < samples.length; i += chunkSize) {
          const subChunk = samples.slice(i, Math.min(i + chunkSize, samples.length));
          if (subChunk.length >= 256) { // Minimum size for processing
            this.detectOnsetRealTime(subChunk);
          }
        }

        // Stop after duration
        if (totalDuration >= duration) {
          mic.stop();
        }
      });

      mic.stream().on('error', (err) => {
        const errorMessage = err && err.message ? err.message : 'Unknown error occurred';
        this.emit('error', { message: errorMessage, error: err });
      });

      mic.stream().on('end', () => {
        this.analyzing = false;
        this.emit('mic-end', { duration: totalDuration });
        
        // Reset state
        this.prevSpectrum = null;
        this.onsetHistory = [];
        this.energyHistory = [];
        this.lastBeatTime = 0;
        this.globalStartTime = null;
      });

      // Return mic instance for manual control
      return mic;
    } catch (err) {
      this.emit('error', { message: 'Failed to start microphone: ' + err.message });
      return null;
    }
  }

  /**
   * Find WAV data chunk offset
   */
  findWavDataOffset(buffer) {
    // Simple WAV parser - find "data" chunk
    for (let i = 0; i < Math.min(200, buffer.length - 4); i++) {
      if (buffer[i] === 0x64 && buffer[i+1] === 0x61 && 
          buffer[i+2] === 0x74 && buffer[i+3] === 0x61) {
        return i + 8; // Skip "data" + size
      }
    }
    return 44; // Default WAV header size
  }

  /**
   * Normalize audio data to -1 to 1 range
   */
  normalizeAudioData(buffer) {
    const samples = [];
    // Convert 16-bit PCM to float
    for (let i = 0; i < buffer.length - 1; i += 2) {
      const sample = buffer.readInt16LE(i);
      samples.push(sample / 32768.0);
    }
    return samples;
  }

  /**
   * Simple low-pass filter
   */
  lowPassFilter(samples, cutoffFreq, sampleRate) {
    const RC = 1.0 / (cutoffFreq * 2 * Math.PI);
    const dt = 1.0 / sampleRate;
    const alpha = dt / (RC + dt);
    
    const filtered = [samples[0]];
    for (let i = 1; i < samples.length; i++) {
      filtered[i] = filtered[i-1] + alpha * (samples[i] - filtered[i-1]);
    }
    return filtered;
  }
}

module.exports = AudioPatternDetector;
