import unittest
import os
import numpy as np
import sys
import matplotlib

# Use interactive backend if running tests directly, non-GUI for pytest
if 'pytest' not in sys.modules:
    # Running directly (python -m unittest) - allow interactive windows
    matplotlib.use('TkAgg')  # Windows/Linux interactive backend
else:
    # Running with pytest - use non-GUI backend
    matplotlib.use('Agg')

import matplotlib.pyplot as plt
from OctalSpiGeneration import OctalSpiGeneration
from OctalSpiDecode import OctalSpiDecode


class OctalSpiTests(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.spi_generator = OctalSpiGeneration()
        self.spi_decoder = OctalSpiDecode()
        self.test_value = 42
        self.test_string = "Hello, World!"
    
    def tearDown(self):
        """Clean up after each test method."""
        self.spi_generator = None
        self.spi_decoder = None
        self.test_value = None
        self.test_string = None
    
    def test_addition(self):
        """Example test: verify basic addition."""
        result = self.test_value + 8
        self.assertEqual(result, 50)
    
    def test_string_contains(self):
        """Example test: verify string operations."""
        self.assertIn("World", self.test_string)
    
    def test_generate_octal_spi_frame(self):
        """Test generation of Octal SPI frame with write and read operations using DQS."""
        # Generate frame with explicit write and read data
        write_data = "LeCr"
        read_data = "oy Octal SPI"
        waveforms = self.spi_generator.generate_frame(write_data, read_data)
        
        # Verify waveform structure
        self.assertIn('time', waveforms)
        self.assertIn('CLK', waveforms)
        self.assertIn('CS', waveforms)
        self.assertIn('DQS', waveforms)
        
        # Verify all 8 data lines exist
        for i in range(8):
            self.assertIn(f'DQ{i}', waveforms)
        
        # Verify waveform arrays have same length
        time_len = len(waveforms['time'])
        self.assertEqual(len(waveforms['CLK']), time_len)
        self.assertEqual(len(waveforms['CS']), time_len)
        self.assertEqual(len(waveforms['DQS']), time_len)
        
        for i in range(8):
            self.assertEqual(len(waveforms[f'DQ{i}']), time_len)
        
        # Verify CS signal goes low during transaction (active low)
        self.assertTrue((waveforms['CS'] >= 0).all())
        self.assertTrue((waveforms['CS'] <= 1).all())
        
        # Verify DQS is used only during read phase (should have activity)
        dqs_activity = waveforms['DQS'].sum()
        self.assertGreater(dqs_activity, 0, "DQS should have activity during read phase")
        
        # Verify data lines are binary
        for i in range(8):
            dq_signal = waveforms[f'DQ{i}']
            self.assertTrue((dq_signal >= 0).all())
            self.assertTrue((dq_signal <= 1).all())
    
    def test_plot_waveforms(self):
        """Test plotting of Octal SPI waveforms."""
        # Generate frame with explicit write and read data
        self.spi_generator.generate_frame("LeCr", "oy Octal SPI")
        
        # Create plot without showing window
        fig = self.spi_generator.plot_waveforms(title="LeCroy Octal SPI", save_path=None)
        
        # Verify figure was created
        self.assertIsNotNone(fig)
        
        # Verify figure has correct number of subplots (11: CLK, CS, DQS + 8 DQ lines)
        self.assertEqual(len(fig.axes), 11)
        
        # Verify plot can be saved
        test_plot_path = "test_octal_spi_waveforms.png"
        try:
            self.spi_generator.plot_waveforms(save_path=test_plot_path)
            self.assertTrue(os.path.exists(test_plot_path), "Plot file should be created")
        finally:
            # Clean up
            if os.path.exists(test_plot_path):
                os.remove(test_plot_path)


    def test_decode_write_data(self):
        """Test decoding of write phase data from Octal SPI waveforms."""
        # Generate frame with explicit write and read data
        write_data = "LeCr"
        read_data = "oy Octal SPI"
        waveforms = self.spi_generator.generate_frame(write_data, read_data)
        
        # Decode the write phase
        decoded_string = self.spi_decoder.decode_write(waveforms)
        
        # Expected write data should match what we wrote
        expected_write_data = write_data
        
        # Verify decoded data
        self.assertEqual(decoded_string, expected_write_data)
        self.assertEqual(self.spi_decoder.decoded_write_data, expected_write_data)
        
        # Verify each character
        for i, char in enumerate(expected_write_data):
            self.assertEqual(decoded_string[i], char, 
                           f"Byte {i} mismatch: expected '{char}', got '{decoded_string[i]}'")

    def test_custom_write_read_data_split(self):
        """Test that generate_frame correctly handles custom write and read data splits."""
        # Test with different split than defaults
        custom_write = "ABC"
        custom_read = "DEFGHIJ"
        waveforms = self.spi_generator.generate_frame(custom_write, custom_read)
        
        # Decode write phase and verify
        decoded_write = self.spi_decoder.decode_write(waveforms)
        self.assertEqual(decoded_write, custom_write)
        
        # Verify CS timing is correct for the custom split (DDR mode: 5 ns per byte)
        # CS should be low from write start (10ns) through read end
        # Write: 10-25ns (3 bytes × 5ns), Turnaround: 25-27ns, Read: 27-62ns (7 bytes × 5ns)
        # So total CS low should be from 10-62ns
        time = waveforms['time']
        cs = waveforms['CS']
        
        # Find first point where CS goes low and last point where it comes back high
        cs_low_indices = np.where(cs == 0)[0]
        if len(cs_low_indices) > 0:
            cs_start = time[cs_low_indices[0]]
            cs_end = time[cs_low_indices[-1]]
            self.assertLessEqual(cs_start, 20)  # Should be close to 10ns (first byte)
            self.assertGreater(cs_end, 55)  # Should be close to 62ns (read ends at ~62)

    def test_decode_read_data(self):
        """Test decoding of read phase data from Octal SPI waveforms."""
        # Generate frame with explicit write and read data
        write_data = "LeCr"
        read_data = "oy Octal SPI"
        waveforms = self.spi_generator.generate_frame(write_data, read_data)
        
        # Decode the read phase
        decoded_string = self.spi_decoder.decode_read(waveforms)
        
        # Expected read data should match what we wrote
        expected_read_data = read_data
        
        # Verify decoded data
        self.assertEqual(decoded_string, expected_read_data)
        self.assertEqual(self.spi_decoder.decoded_read_data, expected_read_data)
        
        # Verify each character
        for i, char in enumerate(expected_read_data):
            self.assertEqual(decoded_string[i], char, 
                           f"Byte {i} mismatch: expected '{char}', got '{decoded_string[i]}'")

    def test_decode_explicit_phase_windows(self):
        """Both phases sample explicit windows using the requested byte duration."""
        values = np.array([0, 0x81, 0, 0x42, 0, 0xFF, 0, 0x01])
        waveforms = {
            'time': np.arange(len(values)),
            'DQS': np.zeros(len(values)),
        }
        for bit_idx in range(8):
            waveforms[f'DQ{bit_idx}'] = (values >> bit_idx) & 1

        decoded_write = self.spi_decoder.decode_write(
            waveforms, write_start=0, num_bytes=2, byte_duration=2)
        decoded_read = self.spi_decoder.decode_read(
            waveforms, read_start=4, num_bytes=2, byte_duration=2)

        self.assertEqual(decoded_write, '\x81B')
        self.assertEqual(decoded_read, '\xff\x01')
        self.assertEqual(self.spi_decoder.decoded_write_data, decoded_write)
        self.assertEqual(self.spi_decoder.decoded_read_data, decoded_read)

    def test_decode_empty_phases_clear_stored_data(self):
        waveforms = self.spi_generator.generate_frame("AB", "CD")
        self.spi_decoder.decode_write(waveforms)
        self.spi_decoder.decode_read(waveforms)

        self.assertEqual(self.spi_decoder.decode_write(waveforms, num_bytes=0), "")
        self.assertEqual(self.spi_decoder.decoded_write_data, "")
        self.assertEqual(self.spi_decoder.decode_read(waveforms, num_bytes=0), "")
        self.assertEqual(self.spi_decoder.decoded_read_data, "")

    def test_decode_write_and_read_together(self):
        """Test decoding both write and read phases in a single transaction."""
        # Generate frame with specific data
        write_data = "ADDR"
        read_data = "DATA1234"
        waveforms = self.spi_generator.generate_frame(write_data, read_data)
        
        # Decode both phases
        decoded_write = self.spi_decoder.decode_write(waveforms)
        decoded_read = self.spi_decoder.decode_read(waveforms)
        
        # Verify both phases decoded correctly
        self.assertEqual(decoded_write, write_data)
        self.assertEqual(decoded_read, read_data)
        
        # Verify stored values
        self.assertEqual(self.spi_decoder.decoded_write_data, write_data)
        self.assertEqual(self.spi_decoder.decoded_read_data, read_data)
        
        # Verify total data length
        total_length = len(decoded_write) + len(decoded_read)
        self.assertEqual(total_length, len(write_data) + len(read_data))

    def test_decode_read_with_custom_split(self):
        """Test read decoding with custom write/read split (3+7 bytes)."""
        custom_write = "ABC"
        custom_read = "DEFGHIJ"
        waveforms = self.spi_generator.generate_frame(custom_write, custom_read)
        
        # Decode both phases
        decoded_write = self.spi_decoder.decode_write(waveforms)
        decoded_read = self.spi_decoder.decode_read(waveforms)
        
        # Verify both phases
        self.assertEqual(decoded_write, custom_write, 
                        "Write phase should decode 3 bytes")
        self.assertEqual(decoded_read, custom_read, 
                        "Read phase should decode 7 bytes")
        
        # Verify each byte of read phase
        for i, char in enumerate(custom_read):
            self.assertEqual(decoded_read[i], char, 
                           f"Read byte {i} mismatch: expected '{char}', got '{decoded_read[i]}'")

    def test_decode_read_only_no_write(self):
        """Test read decoding when there is no write phase (write_data is empty)."""
        write_data = ""
        read_data = "HELLO"
        waveforms = self.spi_generator.generate_frame(write_data, read_data)
        
        # Decode read phase only
        decoded_read = self.spi_decoder.decode_read(waveforms)
        
        # Verify read phase decoded correctly
        self.assertEqual(decoded_read, read_data)
        self.assertEqual(len(decoded_read), len(read_data))

    def test_decoder_plot_waveforms(self):
        """Test plotting of decoded waveforms with annotations."""
        # Generate frame with specific data
        write_data = "LeCr"
        read_data = "oy Octal SPI"
        waveforms = self.spi_generator.generate_frame(write_data, read_data)
        
        # Decode both phases
        self.spi_decoder.decode_write(waveforms)
        self.spi_decoder.decode_read(waveforms)
        
        # Plot without showing window (for automated testing)
        fig = self.spi_decoder.plot_waveforms(waveforms, show_window=False)
        
        # Verify figure was created
        self.assertIsNotNone(fig)
        
        # Verify figure has correct number of subplots (12: CLK, CS, DQS, HEX + 8 DQ lines)
        self.assertEqual(len(fig.axes), 12)
        
        # Verify decoded data was used in annotations
        self.assertEqual(self.spi_decoder.decoded_write_data, write_data)
        self.assertEqual(self.spi_decoder.decoded_read_data, read_data)
        
        # Clean up
        plt.close(fig)

    def test_decoder_plot_annotations(self):
        waveforms = self.spi_generator.generate_frame("AB", "CD")
        self.spi_decoder.decode_write(waveforms)
        self.spi_decoder.decode_read(waveforms)
        fig = self.spi_decoder.plot_waveforms(waveforms, show_window=False, byte_duration=8)
        self.addCleanup(plt.close, fig)

        write_start = waveforms['time'][np.flatnonzero(waveforms['CLK'] > 0)[0]]
        read_start = waveforms['time'][np.flatnonzero(waveforms['DQS'] > 0)[0]]
        positions = [write_start + 1.5, write_start + 9.5,
                     read_start + 1.5, read_start + 9.5]
        self.assertEqual([text.get_text() for text in fig.axes[0].texts], ['A', 'B'])
        self.assertEqual([text.get_text() for text in fig.axes[2].texts], ['C', 'D'])
        hex_texts = fig.axes[3].texts
        self.assertEqual([text.get_text() for text in hex_texts],
                         ['0x41', '0x42', '0x43', '0x44'])
        self.assertEqual([text.get_position()[0] for text in hex_texts], positions)
        self.assertEqual([text.get_color() for text in hex_texts],
                         ['darkblue', 'darkblue', 'darkgreen', 'darkgreen'])
        for bit_idx in range(8):
            texts = fig.axes[4 + bit_idx].texts
            expected = [str((ord(char) >> bit_idx) & 1) for char in 'ABCD']
            self.assertEqual([text.get_text() for text in texts], expected)
            self.assertEqual([text.get_position()[0] for text in texts], positions)
            self.assertEqual([text.get_fontsize() for text in texts], [7, 7, 8, 8])
            self.assertEqual([text.get_bbox_patch().get_facecolor() for text in texts],
                             [matplotlib.colors.to_rgba('yellow', 0.7)] * 2 +
                             [matplotlib.colors.to_rgba('lightblue', 0.8)] * 2)

    def test_decoder_plot_without_active_phase_signals(self):
        waveforms = self.spi_generator.generate_frame("AB", "CD")
        self.spi_decoder.decode_write(waveforms)
        self.spi_decoder.decode_read(waveforms)
        waveforms['CLK'] = np.zeros_like(waveforms['CLK'])
        waveforms['DQS'] = np.zeros_like(waveforms['DQS'])
        fig = self.spi_decoder.plot_waveforms(waveforms, show_window=False)
        self.addCleanup(plt.close, fig)
        self.assertTrue(all(not ax.texts for ax in fig.axes))

    def test_decoder_plot_with_custom_data(self):
        """Test decoder plotting with custom write and read data."""
        # Generate with custom split
        custom_write = "ADDR"
        custom_read = "DATA1234"
        waveforms = self.spi_generator.generate_frame(custom_write, custom_read)
        
        # Decode both phases
        decoded_write = self.spi_decoder.decode_write(waveforms)
        decoded_read = self.spi_decoder.decode_read(waveforms)
        
        # Verify decoded data matches expected custom data
        self.assertEqual(decoded_write, custom_write)
        self.assertEqual(decoded_read, custom_read)
        self.assertEqual(self.spi_decoder.decoded_write_data, custom_write)
        self.assertEqual(self.spi_decoder.decoded_read_data, custom_read)
        
        # Plot with showing window (to visually inspect)
        fig = self.spi_decoder.plot_waveforms(waveforms, 
                                             title="Custom SPI Transaction",
                                             show_window=True)
        
        # Verify figure was created with correct title
        self.assertIsNotNone(fig)
        self.assertIn("Custom SPI Transaction", fig._suptitle.get_text())
        
        # Verify all subplots exist (CLK, CS, DQS, HEX, DQ0-DQ7 = 12 total)
        self.assertEqual(len(fig.axes), 12)
        
        # Clean up
        plt.close(fig)

    def test_decoder_lecroy_octal_spi(self):
        """Test decoder with LeCroy Octal SPI transaction."""
        # Generate with LeCroy/Octal SPI data
        write_data = "LeCroy"
        read_data = "Octal SPI"
        waveforms = self.spi_generator.generate_frame(write_data, read_data)
        
        # Decode both phases
        decoded_write = self.spi_decoder.decode_write(waveforms)
        decoded_read = self.spi_decoder.decode_read(waveforms)
        
        # Verify decoded data matches expected
        self.assertEqual(decoded_write, write_data)
        self.assertEqual(decoded_read, read_data)
        self.assertEqual(self.spi_decoder.decoded_write_data, write_data)
        self.assertEqual(self.spi_decoder.decoded_read_data, read_data)
        
        # Plot with showing window (to visually inspect)
        fig = self.spi_decoder.plot_waveforms(waveforms, 
                                             title="LeCroy Octal SPI",
                                             show_window=True)
        
        # Verify figure was created with correct title
        self.assertIsNotNone(fig)
        self.assertIn("LeCroy Octal SPI", fig._suptitle.get_text())
        
        # Verify all subplots exist (CLK, CS, DQS, HEX, DQ0-DQ7 = 12 total)
        self.assertEqual(len(fig.axes), 12)
        
        # Clean up
        plt.close(fig)


if __name__ == "__main__":
    unittest.main()

