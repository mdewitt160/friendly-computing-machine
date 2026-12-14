# Octal SPI (xSPI) DDR Waveform Generator and Decoder

A comprehensive Python implementation for generating and decoding Octal SPI waveforms in DDR (Double Data Rate) mode with full visualization capabilities.

## Overview

This project provides tools to:
- **Generate** Octal SPI DDR waveforms with configurable write and read data
- **Decode** captured waveforms back to ASCII text
- **Visualize** waveforms with synchronized clock, data strobe (DQS), and 8 data lines (DQ0-DQ7)
- **Annotate** waveforms with ASCII characters, hexadecimal values, and binary bit values

## Features

### DDR Mode (100 MHz)
- **Clock Frequency**: 100 MHz (10 ns period)
- **Clock Duty Cycle**: 50% (5 ns HIGH + 5 ns LOW)
- **Data Rate**: 0.5 clock cycles per byte (2 bytes per clock cycle)
- **Byte Duration**: 5 ns per byte
- **Clock Edge Alignment**: Centered in each byte window for proper DDR sampling

### Waveform Architecture
```
Write Phase: 10-30 ns (4 bytes × 5 ns)
├─ CLK: 10-30 ns, edges centered at byte centers
├─ CS: 10-30 ns (active LOW)
└─ DQ0-DQ7: Write data strobed on CLK edges

Turnaround: 30-40 ns (10 ns delay)

Read Phase: 40-100 ns (12 bytes × 5 ns)
├─ DQS: 40-100 ns, synchronized with read data
├─ CS: 40-100 ns (active LOW)
└─ DQ0-DQ7: Read data valid when strobed by DQS
```

### Visualization
The interactive plot displays:
1. **CLK** - Clock signal with byte labels (ASCII characters)
2. **CS** - Chip Select (active LOW)
3. **DQS** - Data Strobe signal with byte labels for read phase
4. **HEX** - Hexadecimal values (0xNN) for decoded bytes
5. **DQ0-DQ7** - Individual data lines with bit values (0 or 1)

All annotations are aligned at clock edge sample points for easy verification.

## Project Structure

```
OctalSpiGeneration.py    - Waveform generator
  └─ generate_frame()    - Creates DDR waveforms
  └─ plot_waveforms()    - Displays waveforms

OctalSpiDecode.py        - Waveform decoder
  └─ decode_write()      - Decodes write phase data
  └─ decode_read()       - Decodes read phase data
  └─ plot_waveforms()    - Displays annotated waveforms

OctalSpiTests.py         - Comprehensive test suite (13 tests)
```

## Usage

### Generate and Decode Waveforms

```python
from OctalSpiGeneration import OctalSpiGeneration
from OctalSpiDecode import OctalSpiDecode

# Generate waveforms
generator = OctalSpiGeneration()
waveforms = generator.generate_frame(write_data="LeCroy", read_data="Octal SPI")

# Decode waveforms
decoder = OctalSpiDecode()
write_data = decoder.decode_write(waveforms)
read_data = decoder.decode_read(waveforms)

print(f"Write Data: {write_data}")  # Output: Write Data: LeCroy
print(f"Read Data: {read_data}")    # Output: Read Data: Octal SPI

# Plot with interactive window
fig = decoder.plot_waveforms(waveforms, 
                            title="Octal SPI DDR Transaction",
                            show_window=True)
```

### Generate Custom Data Splits

```python
# Generate with different data lengths
waveforms = generator.generate_frame(write_data="ADDR", read_data="DATA1234")

# Decode both phases
decoder.decode_write(waveforms)
decoder.decode_read(waveforms)

# Plot
fig = decoder.plot_waveforms(waveforms, show_window=True)
```

## Running Tests

Execute the full test suite:

```bash
python -m pytest OctalSPI/OctalSpiTests.py -v
```

Test coverage includes:
- ✅ Waveform generation with default and custom data
- ✅ Write phase decoding
- ✅ Read phase decoding (auto-detect and explicit)
- ✅ Read-only mode (no write phase)
- ✅ Combined write-read transactions
- ✅ Interactive plotting with custom titles
- ✅ Decoded data verification
- ✅ Subplot structure validation (12 axes)

All 13 tests passing ✓

## Class Documentation

### OctalSpiGeneration

```python
class OctalSpiGeneration:
    def generate_frame(self, write_data="LeCr", read_data="oy Octal SPI") -> dict
        """Generate Octal SPI DDR frame with write and read phases."""
        
    def plot_waveforms(self, title="LeCroy Octal SPI", save_path=None) -> Figure
        """Plot generated waveforms."""
```

**Parameters:**
- `write_data`: ASCII string for write phase (variable length)
- `read_data`: ASCII string for read phase (variable length)
- `title`: Plot title (default: "LeCroy Octal SPI")
- `save_path`: Optional PNG save location (not used if show_window=True)

**Returns:**
- Dictionary with keys: `time`, `CLK`, `CS`, `DQS`, `DQ0`-`DQ7`

### OctalSpiDecode

```python
class OctalSpiDecode:
    def decode_write(self, waveforms, write_start=10, num_bytes=None, 
                     byte_duration=5) -> str
        """Decode write phase data from waveforms."""
        
    def decode_read(self, waveforms, read_start=None, num_bytes=None,
                    byte_duration=5) -> str
        """Decode read phase data from waveforms."""
        
    def plot_waveforms(self, waveforms, title="Octal SPI Decoded Waveforms",
                       show_window=True, byte_duration=5) -> Figure
        """Plot annotated waveforms with decoded data."""
```

**Auto-detection:**
- `write_start`: Auto-detected from CLK signal if None
- `read_start`: Auto-detected from DQS signal if None
- `num_bytes`: Auto-detected from signal duration if None

## Timing Specifications

### Clock and Data Strobe (100 MHz DDR)
| Signal | Frequency | Period | Duty Cycle | Phase Offset |
|--------|-----------|--------|-----------|--------------|
| CLK | 100 MHz | 10 ns | 50% | +2.5 ns |
| DQS | 100 MHz | 10 ns | 50% | +2.5 ns |
| Byte Duration | - | 5 ns | - | - |

### Transaction Timing
| Phase | Start | Duration | Description |
|-------|-------|----------|-------------|
| Write | 10 ns | 20 ns | 4 bytes × 5 ns |
| Turnaround | 30 ns | 10 ns | CS HIGH, no data |
| Read | 40 ns | 60 ns | 12 bytes × 5 ns |
| **Total** | **0 ns** | **100 ns** | **Complete transaction** |

### Sample Points (DDR - Both Clock Edges)
- **Byte 0**: 12.5 ns (rising edge)
- **Byte 1**: 17.5 ns (falling edge)
- **Byte 2**: 22.5 ns (rising edge)
- **Byte 3**: 27.5 ns (falling edge)
- Pattern repeats every 10 ns (clock period)

## Plot Annotation Layout

The 12-subplot visualization provides:

```
Axis 0:  CLK signal with ASCII byte labels (write phase)
Axis 1:  CS signal (Chip Select, active LOW)
Axis 2:  DQS signal with ASCII byte labels (read phase)
Axis 3:  HEX values (0xNN) for decoded bytes
Axes 4-11: DQ0-DQ7 with binary bit values (0 or 1)
```

**Color Scheme:**
- Write phase annotations: Blue
- Read phase annotations: Green
- Bit values: Yellow circles (write), Light blue circles (read)

## Notes

### JEDEC xSPI Compliance
This implementation follows the core DDR principles of JEDEC xSPI (JESD251D) with:
- ✅ Octal mode (8 data lines)
- ✅ DDR operation (both clock edges)
- ✅ DQS strobe signal
- ✅ 50% clock duty cycle
- ✅ Proper clock-data phase alignment

For full compliance verification, cross-reference against your target device's datasheet.

### Performance
- Waveform generation: < 1 ms
- Decoding: < 1 ms
- Interactive plotting: Opens in separate window (non-blocking)
- Test suite: ~3 seconds for all 13 tests

## Requirements

- Python 3.6+
- NumPy
- Matplotlib
- unittest (standard library)

## Future Enhancements

- [ ] Variable frequency support (beyond 100 MHz)
- [ ] Command phase support (ADDR + DATA modes)
- [ ] DQS pre-amble/post-amble configuration
- [ ] Setup/hold time margin visualization
- [ ] Output enable (OE) signal modeling
- [ ] Export to standard waveform formats (VCD, Wavedrom)

## License

This project is provided as-is for educational and testing purposes.

## References

- JEDEC xSPI Standard (JESD251D)
- Octal SPI Flash Memory Datasheets (Micron, Spansion, Macronix, etc.)
- DDR Signaling Principles
