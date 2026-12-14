import matplotlib.pyplot as plt
import numpy as np


class OctalSpiGeneration:
    """Class for generating Octal SPI configurations and waveforms."""
    
    def __init__(self):
        """Initialize the OctalSpiGeneration instance."""
        self.initialized = True
        self.clock_frequency = 100e6  # 100 MHz for DDR mode
        self.time_unit = 1e-9  # nanoseconds
        self.waveforms = {}
        self.mode = "DDR"  # Double Data Rate mode
    
    def generate_frame(self, write_data="LeCr", read_data="oy Octal SPI"):
        """
        Generate a complete Octal SPI DDR frame with write and read operations.
        
        Timing Architecture (DDR Mode at 100 MHz):
        - Clock Frequency: 100 MHz (10 ns period)
        - Clock Cycles per Byte: 0.5 cycles (data on both rising and falling edges)
        - Byte Duration: 5 ns per byte (2 bytes per clock cycle)
        - Clock Edges: Centered in each byte window for proper sampling
        - Turnaround: 10 ns gap between write and read phases
        
        Clock Edge Alignment (Write Phase):
        - Byte 0 (10-15 ns): Rising edge at 12.5 ns (center)
        - Byte 1 (15-20 ns): Falling edge at 17.5 ns (center)
        - Byte 2 (20-25 ns): Rising edge at 22.5 ns (center)
        - Byte 3 (25-30 ns): Falling edge at 27.5 ns (center)
        
        Example for 4-byte write ("LeCr") + 12-byte read ("oy Octal SPI"):
        - Write Phase: 10-30 ns (4 bytes × 5 ns = 20 ns)
        - Clock extends to: 35 ns (one more half-cycle for complete clock context)
        - Turnaround: 30-40 ns (10 ns delay, CS high)
        - Read Phase: 40-100 ns (12 bytes × 5 ns = 60 ns)
        - Total Transaction: 100 ns
        
        Clock Period: 10 ns (5 ns HIGH + 5 ns LOW)
        DDR: Data sampled with clock edges centered in byte windows
        
        Args:
            write_data: Data string to transmit in write phase (default "LeCr")
            read_data: Data string to receive in read phase (default "oy Octal SPI")
            
        Returns:
            dict: Dictionary containing waveform data for all signals
        """
        # Convert strings to bytes
        write_bytes = write_data.encode('ascii')
        read_bytes = read_data.encode('ascii')
        
        # Time parameters (in nanoseconds)
        # Clock frequency: 100 MHz = 10 ns period
        # Each byte occupies: 5 ns (0.5 cycles due to DDR - both rising and falling edges)
        t_clk = 10  # Clock period = 10 ns
        t_byte = 5  # 5 ns per byte (DDR: 2 bytes per clock cycle)
        t_total = 150  # Total time for frame (ns)
        time_points = np.arange(0, t_total, 0.1)
        
        # Initialize waveform dictionary
        waveforms = {
            'time': time_points,
            'CLK': np.zeros_like(time_points),
            'CS': np.ones_like(time_points),  # Active low
            'DQS': np.zeros_like(time_points),
        }
        
        # Initialize 8 data lines for Octal SPI
        for i in range(8):
            waveforms[f'DQ{i}'] = np.zeros_like(time_points)
        
        # Write Phase: Transmit write_data
        write_start = 10
        num_write_bytes = len(write_bytes)
        write_data_duration = num_write_bytes * t_byte  # 5 ns per byte
        # Clock ends exactly when data ends (no extension for write phase)
        # For DDR, N bytes = N/2 clock cycles
        # 4 bytes = 2 complete cycles (20 ns)
        write_clk_end = write_start + write_data_duration
        
        # Read Phase: Receive read_data
        turnaround_start = write_start + write_data_duration  # Turnaround starts when data ends
        turnaround_duration = 10  # 10 ns gap between write and read
        read_start = turnaround_start + turnaround_duration
        num_read_bytes = len(read_bytes)
        read_duration = num_read_bytes * t_byte  # 5 ns per byte
        # Both CS and DQS end exactly when read data ends (no extension)
        read_end = read_start + read_duration
        
        # Set CS low only during actual write and read data, not during extended clock
        waveforms['CS'] = np.where(
            ((time_points >= write_start) & (time_points <= (write_start + write_data_duration))) |
            ((time_points >= read_start) & (time_points <= read_end)),
            0, 1
        )
        
        # Generate clock signal (10ns period = 100MHz) - ONLY during write data phase
        # DDR mode: Clock edges centered in each byte window for proper sampling
        # Byte 0 (10-15 ns): Rising edge at center (12.5 ns)
        # Byte 1 (15-20 ns): Falling edge at center (17.5 ns)
        # Byte 2 (20-25 ns): Rising edge at center (22.5 ns)
        # Byte 3 (25-30 ns): Falling edge at center (27.5 ns)
        clock_phase_offset = t_byte / 2  # 2.5 ns offset to center edges
        waveforms['CLK'] = np.where(
            (time_points >= write_start) & (time_points <= write_clk_end),
            ((time_points - write_start - clock_phase_offset) % 10 < 5).astype(int),
            0
        )
        
        # Write data on DQ lines (DDR: 2 bytes per clock cycle due to both edges)
        # Rising edge samples at 5 ns into the cycle, falling edge at 15 ns (or 5 ns in next cycle)
        for byte_idx, byte_val in enumerate(write_bytes):
            t_start = write_start + byte_idx * t_byte
            t_end = t_start + t_byte
            bit_values = [(byte_val >> i) & 1 for i in range(8)]
            for dq_idx, bit in enumerate(bit_values):
                waveforms[f'DQ{dq_idx}'] = np.where(
                    (time_points >= t_start) & (time_points <= t_end),
                    bit, waveforms[f'DQ{dq_idx}']
                )
        
        # Generate DQS strobe signal (synchronized with read phase) - ONLY during read data phase
        # DDR mode: Clock edges centered in each byte window for proper sampling
        # Same phase offset as write clock for consistent timing
        waveforms['DQS'] = np.where(
            (time_points >= read_start) & (time_points <= read_end),
            ((time_points - read_start - clock_phase_offset) % 10 < 5).astype(int),
            0
        )
        
        # Read data on DQ lines (DDR: 2 bytes per clock cycle)
        for byte_idx, byte_val in enumerate(read_bytes):
            t_start = read_start + byte_idx * t_byte
            t_end = t_start + t_byte
            bit_values = [(byte_val >> i) & 1 for i in range(8)]
            for dq_idx, bit in enumerate(bit_values):
                waveforms[f'DQ{dq_idx}'] = np.where(
                    (time_points >= t_start) & (time_points <= t_end),
                    bit, waveforms[f'DQ{dq_idx}']
                )
        
        # Tri-state (clear) all DQ lines after read phase ends
        for i in range(8):
            waveforms[f'DQ{i}'] = np.where(
                time_points > read_end,
                0, waveforms[f'DQ{i}']
            )
        
        self.waveforms = waveforms
        return waveforms
    
    def plot_waveforms(self, title="LeCroy Octal SPI", save_path=None):
        """
        Plot the generated waveforms.
        
        Args:
            title: Title for the plot
            save_path: Optional path to save the plot
            
        Returns:
            matplotlib.figure.Figure: The figure object
        """
        if not self.waveforms:
            raise ValueError("No waveforms generated. Call generate_frame() first.")
        
        time = self.waveforms['time']
        
        # Create figure with subplots
        fig, axes = plt.subplots(11, 1, figsize=(14, 10), sharex=True)
        fig.suptitle(title, fontsize=14, fontweight='bold')
        
        signal_names = ['CLK', 'CS', 'DQS'] + [f'DQ{i}' for i in range(8)]
        
        for idx, (ax, signal_name) in enumerate(zip(axes, signal_names)):
            signal = self.waveforms[signal_name]
            ax.plot(time, signal, 'b-', linewidth=2, label=signal_name)
            ax.fill_between(time, 0, signal, alpha=0.3)
            ax.set_ylabel(signal_name, fontweight='bold')
            ax.set_ylim(-0.5, 1.5)
            ax.set_yticks([0, 1])
            ax.grid(True, alpha=0.3)
            ax.legend(loc='upper right')
        
        axes[-1].set_xlabel('Time (ns)', fontweight='bold')
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
        
        return fig
