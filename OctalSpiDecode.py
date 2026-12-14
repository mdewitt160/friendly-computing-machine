import numpy as np
import matplotlib.pyplot as plt


class OctalSpiDecode:
    """Class for decoding Octal SPI waveforms and extracting data."""
    
    def __init__(self):
        """Initialize the OctalSpiDecode instance."""
        self.initialized = True
        self.decoded_write_data = None
        self.decoded_read_data = None
    
    def decode_write(self, waveforms, write_start=10, num_bytes=None, byte_duration=5):
        """
        Decode write phase data from Octal SPI waveforms (DDR mode).
        
        Args:
            waveforms: Dictionary containing waveform data with time and DQ0-DQ7 signals
            write_start: Start time of write phase in ns (default 10)
            num_bytes: Number of bytes in write phase (default None, auto-detect)
            byte_duration: Duration per byte in ns (default 5 for DDR mode)
            
        Returns:
            str: Decoded ASCII string from write phase
        """
        time = waveforms['time']
        
        # If num_bytes not specified, auto-detect by looking at DQ data activity and CS signal
        if num_bytes is None:
            cs_signal = waveforms['CS']
            
            # Find the first point where CS transitions from LOW (0) to HIGH (1)
            # This marks the end of the write phase
            write_end = None
            for i in range(len(cs_signal) - 1):
                if cs_signal[i] == 0 and cs_signal[i+1] > 0:
                    write_end = time[i]
                    break
            
            if write_end is not None:
                num_bytes = int(round((write_end - write_start) / byte_duration))
            else:
                # Fallback: use hardcoded 4 if CS signal transition not found
                num_bytes = 4
        
        decoded_bytes = []
        
        # Extract each byte
        for byte_idx in range(num_bytes):
            byte_start = write_start + byte_idx * byte_duration
            byte_end = byte_start + byte_duration
            
            # Find the middle of the byte window for sampling
            sample_time = byte_start + byte_duration / 2
            
            # Find the closest time index
            time_idx = np.argmin(np.abs(time - sample_time))
            
            # Extract bit values from DQ0-DQ7 at this time
            byte_value = 0
            for bit_idx in range(8):
                dq_signal = waveforms[f'DQ{bit_idx}']
                bit_value = int(np.round(dq_signal[time_idx]))
                # DQ0 is LSB (bit 0), DQ7 is MSB (bit 7)
                byte_value |= (bit_value << bit_idx)
            
            # Convert byte to ASCII character
            decoded_bytes.append(chr(byte_value))
        
        decoded_string = ''.join(decoded_bytes)
        self.decoded_write_data = decoded_string
        return decoded_string

    def decode_read(self, waveforms, read_start=None, num_bytes=None, byte_duration=5):
        """
        Decode read phase data from Octal SPI waveforms (DDR mode).
        
        Args:
            waveforms: Dictionary containing waveform data with time and DQ0-DQ7 signals
            read_start: Start time of read phase in ns (default None, auto-detect)
            num_bytes: Number of bytes in read phase (default None, auto-detect)
            byte_duration: Duration per byte in ns (default 5 for DDR mode)
            
        Returns:
            str: Decoded ASCII string from read phase
        """
        time = waveforms['time']
        dqs_signal = waveforms['DQS']
        
        # Auto-detect read_start by finding when DQS first becomes active
        if read_start is None:
            dqs_active_indices = np.where(dqs_signal > 0)[0]
            if len(dqs_active_indices) > 0:
                # DQS first goes HIGH at the center of the first byte
                # So actual read_start is one half-byte (2.5 ns) earlier
                dqs_first_high = time[dqs_active_indices[0]]
                read_start = dqs_first_high - byte_duration / 2
            else:
                # Fallback: no DQS signal means no read phase
                self.decoded_read_data = ""
                return ""
        
        # If num_bytes not specified, auto-detect by finding when DQS ends
        if num_bytes is None:
            dqs_active_indices = np.where(dqs_signal > 0)[0]
            if len(dqs_active_indices) > 0:
                dqs_end = time[dqs_active_indices[-1]]
                # dqs_end is when the DQS signal last goes HIGH
                # Calculate num_bytes and round up to ensure we don't lose partial bytes
                num_bytes = int(np.ceil((dqs_end - read_start) / byte_duration))
            else:
                # Fallback: use 0 if DQS signal not found
                num_bytes = 0
        
        # Return empty string if no read data
        if num_bytes <= 0:
            self.decoded_read_data = ""
            return ""
        
        decoded_bytes = []
        
        # Extract each byte
        for byte_idx in range(num_bytes):
            byte_start = read_start + byte_idx * byte_duration
            byte_end = byte_start + byte_duration
            
            # Find the middle of the byte window for sampling
            sample_time = byte_start + byte_duration / 2
            
            # Find the closest time index
            time_idx = np.argmin(np.abs(time - sample_time))
            
            # Extract bit values from DQ0-DQ7 at this time
            byte_value = 0
            for bit_idx in range(8):
                dq_signal = waveforms[f'DQ{bit_idx}']
                bit_value = int(np.round(dq_signal[time_idx]))
                # DQ0 is LSB (bit 0), DQ7 is MSB (bit 7)
                byte_value |= (bit_value << bit_idx)
            
            # Convert byte to ASCII character
            decoded_bytes.append(chr(byte_value))
        
        decoded_string = ''.join(decoded_bytes)
        self.decoded_read_data = decoded_string
        return decoded_string

    def plot_waveforms(self, waveforms, title="Octal SPI Decoded Waveforms", show_window=True, byte_duration=5):
        """
        Plot annotated waveforms with decoded write and read data overlays.
        
        Args:
            waveforms: Dictionary containing waveform data with time and DQ0-DQ7 signals
            title: Title for the plot (default "Octal SPI Decoded Waveforms")
            show_window: Whether to show interactive window (default True)
            byte_duration: Duration per byte in ns (default 5 for DDR mode)
            
        Returns:
            matplotlib.figure.Figure: The generated figure object
        """
        time = waveforms['time']
        
        # Create figure with subplots for each signal (12 total: CLK, CS, DQS, HEX, DQ0-DQ7)
        fig, axes = plt.subplots(12, 1, figsize=(14, 13), sharex=True)
        fig.suptitle(title, fontsize=14, fontweight='bold')
        
        # Plot CLK signal
        ax = axes[0]
        ax.plot(time, waveforms['CLK'], 'b-', linewidth=2, label='CLK')
        ax.set_ylabel('CLK', fontweight='bold')
        ax.set_ylim(-0.1, 1.1)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right')
        
        # Annotate write phase byte positions on CLK (centered at clock edges)
        if self.decoded_write_data:
            clk_active = np.where(waveforms['CLK'] > 0)[0]
            if len(clk_active) > 0:
                clk_start = time[clk_active[0]]
                for byte_idx, char in enumerate(self.decoded_write_data):
                    # Place character label at sample point, shifted 1/4 cycle (2.5 ns) to the left
                    sample_time = clk_start + (byte_idx + 0.5) * byte_duration - 2.5
                    ax.text(sample_time, 1.15, char, ha='center', fontsize=10, 
                           fontweight='bold', color='blue')
        
        # Plot CS signal
        ax = axes[1]
        ax.plot(time, waveforms['CS'], 'r-', linewidth=2, label='CS (active LOW)')
        ax.set_ylabel('CS', fontweight='bold')
        ax.set_ylim(-0.1, 1.1)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right')
        
        # Plot DQS signal
        ax = axes[2]
        ax.plot(time, waveforms['DQS'], 'g-', linewidth=2, label='DQS')
        ax.set_ylabel('DQS', fontweight='bold')
        ax.set_ylim(-0.1, 1.1)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper right')
        
        # Annotate read phase on DQS (centered at DQS edges)
        if self.decoded_read_data:
            dqs_active = np.where(waveforms['DQS'] > 0)[0]
            if len(dqs_active) > 0:
                dqs_start = time[dqs_active[0]]
                for byte_idx, char in enumerate(self.decoded_read_data):
                    byte_center = dqs_start + (byte_idx + 0.5) * byte_duration - 2.5
                    ax.text(byte_center, 1.15, char, ha='center', fontsize=10, 
                           fontweight='bold', color='green')
        
        # Plot HEX values (decoded bytes as hexadecimal)
        ax = axes[3]
        ax.set_ylabel('HEX', fontweight='bold')
        ax.set_ylim(-0.1, 1.1)
        ax.grid(True, alpha=0.3)
        ax.set_yticks([])  # No y-axis ticks for HEX display
        
        # Annotate write phase hex values
        if self.decoded_write_data:
            clk_active = np.where(waveforms['CLK'] > 0)[0]
            if len(clk_active) > 0:
                clk_start = time[clk_active[0]]
                for byte_idx, char in enumerate(self.decoded_write_data):
                    byte_value = ord(char)
                    hex_str = f"0x{byte_value:02X}"
                    sample_time = clk_start + (byte_idx + 0.5) * byte_duration - 2.5
                    ax.text(sample_time, 0.5, hex_str, ha='center', va='center', 
                           fontsize=9, fontweight='bold', color='darkblue')
        
        # Annotate read phase hex values
        if self.decoded_read_data:
            dqs_active = np.where(waveforms['DQS'] > 0)[0]
            if len(dqs_active) > 0:
                dqs_start = time[dqs_active[0]]
                for byte_idx, char in enumerate(self.decoded_read_data):
                    byte_value = ord(char)
                    hex_str = f"0x{byte_value:02X}"
                    sample_time = dqs_start + (byte_idx + 0.5) * byte_duration - 2.5
                    ax.text(sample_time, 0.5, hex_str, ha='center', va='center', 
                           fontsize=9, fontweight='bold', color='darkgreen')
        
        # Plot DQ lines (data lines)
        for dq_idx in range(8):
            ax = axes[4 + dq_idx]
            dq_signal = waveforms[f'DQ{dq_idx}']
            ax.plot(time, dq_signal, 'purple', linewidth=2, label=f'DQ{dq_idx}')
            ax.set_ylabel(f'DQ{dq_idx}', fontweight='bold')
            ax.set_ylim(-0.1, 1.1)
            ax.grid(True, alpha=0.3)
            ax.legend(loc='upper right')
            
            # Add bit value annotations for write phase at clock edges (DQ-specific)
            if self.decoded_write_data:
                clk_active = np.where(waveforms['CLK'] > 0)[0]
                if len(clk_active) > 0:
                    clk_start = time[clk_active[0]]
                    for byte_idx, char in enumerate(self.decoded_write_data):
                        byte_value = ord(char)
                        bit_value = (byte_value >> dq_idx) & 1
                        # Sample time shifted 1/4 cycle to the left
                        sample_time = clk_start + (byte_idx + 0.5) * byte_duration - 2.5
                        # Position bit annotation at clock edge center, mid-height
                        ax.text(sample_time, 0.5, str(bit_value), 
                               ha='center', va='center', fontsize=7, 
                               fontweight='bold', 
                               bbox=dict(boxstyle='circle', facecolor='yellow', alpha=0.7))
            
            # Add bit value annotations for read phase at DQS edges (DQ-specific)
            if self.decoded_read_data:
                dqs_active = np.where(waveforms['DQS'] > 0)[0]
                if len(dqs_active) > 0:
                    dqs_start = time[dqs_active[0]]
                    for byte_idx, char in enumerate(self.decoded_read_data):
                        byte_value = ord(char)
                        bit_value = (byte_value >> dq_idx) & 1
                        # Sample time shifted 1/4 cycle to the left
                        sample_time = dqs_start + (byte_idx + 0.5) * byte_duration - 2.5
                        # Position annotation centered at signal level (y=0.5)
                        ax.text(sample_time, 0.5, str(bit_value), 
                               ha='center', va='center', fontsize=8, 
                               fontweight='bold',
                               bbox=dict(boxstyle='circle', facecolor='lightblue', alpha=0.8))
        
        # Set X-axis label
        axes[-1].set_xlabel('Time (ns)', fontweight='bold')
        
        # Adjust layout
        plt.tight_layout()
        
        # Show window if requested
        if show_window:
            plt.show()
        
        return fig

