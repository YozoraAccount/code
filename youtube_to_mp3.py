import os
import sys
import threading
import subprocess
from tkinter import Tk, Label, Entry, Button, filedialog, END, scrolledtext, messagebox
from tkinter import ttk

# --- Core Logic with yt-dlp ---
def check_ytdlp():
    """Checks if yt-dlp is installed."""
    try:
        subprocess.run([sys.executable, '-m', 'yt_dlp', '--version'], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("\n--- ⚠️ WARNING: yt-dlp not found! ---")
        print("Please install yt-dlp with: pip install yt-dlp")
        return False

class YouTubeDownloader:
    def download_video(self, url: str, output_path: str = '.', progress_callback=None, quality: str = None):
        """
        Downloads a YouTube video's audio and converts it to MP3 using yt-dlp.
        """
        try:
            # Ensure the output directory exists
            os.makedirs(output_path, exist_ok=True)
            
            # Build yt-dlp command
            cmd = [
                sys.executable,
                '-m', 'yt_dlp',
                '--extract-audio',
                '--audio-format', 'mp3',
                '--output', os.path.join(output_path, '%(title)s.%(ext)s'),
                url
            ]
            
            # Add quality option if specified
            if quality:
                cmd.extend(['--audio-quality', quality.replace('kbps', '')])
            
            print(f"Downloading from: {url}")
            
            # Run yt-dlp command
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Read output line by line for progress updates
            for line in process.stdout:
                print(line.strip())
                # You can parse the line for progress information if needed
                if progress_callback and '[download]' in line and '%' in line:
                    try:
                        # Extract percentage from yt-dlp output
                        percent_str = line.split('%')[0].split()[-1]
                        if percent_str.replace('.', '').isdigit():
                            progress_callback(float(percent_str))
                    except:
                        pass
            
            process.wait()
            
            if process.returncode == 0:
                print("\n✅ Download and conversion successful!")
            else:
                print(f"\n❌ Download failed with return code: {process.returncode}")
                
        except Exception as e:
            print(f"\n❌ An unexpected error occurred: {e}")

    def process_playlist(self, playlist_url: str, output_path: str, progress_callback=None, quality: str = None):
        """
        Downloads all videos in a playlist using yt-dlp.
        """
        try:
            # Build yt-dlp command for playlist
            cmd = [
                sys.executable,
                '-m', 'yt_dlp',
                '--extract-audio',
                '--audio-format', 'mp3',
                '--output', os.path.join(output_path, '%(playlist_index)s - %(title)s.%(ext)s'),
                playlist_url
            ]
            
            # Add quality option if specified
            if quality:
                cmd.extend(['--audio-quality', quality.replace('kbps', '')])
            
            print(f"Processing playlist: {playlist_url}")
            
            # Run yt-dlp command
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Read output line by line
            for line in process.stdout:
                print(line.strip())
                if progress_callback and '[download]' in line and '%' in line:
                    try:
                        percent_str = line.split('%')[0].split()[-1]
                        if percent_str.replace('.', '').isdigit():
                            progress_callback(float(percent_str))
                    except:
                        pass
            
            process.wait()
            
            if process.returncode == 0:
                print("\n✅ Playlist download complete!")
            else:
                print(f"\n❌ Playlist download failed with return code: {process.returncode}")
                
        except Exception as e:
            print(f"\n❌ Could not process playlist. Error: {e}")

    def get_audio_qualities(self, url: str):
        """Fetches available audio formats using yt-dlp."""
        try:
            cmd = [sys.executable, '-m', 'yt_dlp', '--list-formats', '--extract-audio', url]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                # Parse the output to extract audio qualities
                # This is a simplified version - you might want to improve the parsing
                qualities = ['64', '128', '192', '256', '320']  # Common MP3 bitrates
                return [f"{q}kbps" for q in qualities]
            else:
                print("Could not fetch qualities")
                return []
                
        except Exception as e:
            print(f"Could not fetch qualities: {e}")
            return []

# --- GUI Application Class (mostly unchanged) ---
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("YT to MP3 Downloader (yt-dlp)")
        self.root.geometry("550x450")
        self.root.resizable(False, False)

        self.downloader = YouTubeDownloader()
        self.output_path = os.path.expanduser("~/Downloads")  # Default to user's Downloads folder

        # URL Entry
        Label(root, text="YouTube URL:").pack(pady=5)
        self.url_entry = Entry(root, width=60)
        self.url_entry.pack(padx=10, pady=5)

        # Output Path Selection
        self.path_label = Label(root, text=f"Saving to: {os.path.abspath(self.output_path)}")
        self.path_label.pack(pady=(5,0))
        Button(root, text="Choose Folder", command=self.choose_directory).pack(pady=5)

        # Quality Selection
        quality_frame = ttk.Frame(root)
        quality_frame.pack(pady=5)
        Label(quality_frame, text="Audio Quality:").pack(side='left', padx=5)
        self.quality_combobox = ttk.Combobox(quality_frame, state="readonly")
        self.quality_combobox['values'] = ['64kbps', '128kbps', '192kbps', '256kbps', '320kbps']
        self.quality_combobox.set('128kbps')  # Default quality
        self.quality_combobox.pack(side='left', padx=5)

        ttk.Separator(root, orient='horizontal').pack(fill='x', padx=20, pady=10)

        # Download Button
        self.download_button = Button(root, text="Download and Convert", command=self.start_download_thread)
        self.download_button.pack(pady=10)

        self.progress_bar = ttk.Progressbar(root, orient='horizontal', length=400, mode='determinate')
        self.progress_bar.pack(pady=10)

        # Status/Log Area
        self.status_area = scrolledtext.ScrolledText(root, wrap='word', height=10)
        self.status_area.pack(padx=10, pady=10, fill="both", expand=True)
        
        # Redirect stdout to the status area
        sys.stdout = self.RedirectText(self.status_area)

    def choose_directory(self):
        path = filedialog.askdirectory()
        if path:
            self.output_path = path
            self.path_label.config(text=f"Saving to: {os.path.abspath(self.output_path)}")

    def start_download_thread(self):
        url = self.url_entry.get().strip()
        if not url:
            print("Please enter a URL.")
            return
        
        self.progress_bar['value'] = 0
        self.status_area.delete('1.0', END)  # Clear previous logs
        self.download_button.config(state="disabled", text="Downloading...")
        # Run the download in a separate thread to keep the GUI responsive
        thread = threading.Thread(target=self.run_download, args=(url,))
        thread.daemon = True
        thread.start()

    def update_progress(self, percentage):
        """GUI-safe progress bar update."""
        self.progress_bar['value'] = percentage
        self.root.update_idletasks()

    def run_download(self, url):
        selected_quality = self.quality_combobox.get() or None
        try:
            print(f"Processing URL: {url}")
            if selected_quality:
                print(f"Selected quality: {selected_quality}")

            if 'playlist' in url.lower() or 'list=' in url:
                self.downloader.process_playlist(url, self.output_path, 
                                               progress_callback=self.update_progress, 
                                               quality=selected_quality)
            else:
                self.downloader.download_video(url, self.output_path, 
                                             progress_callback=self.update_progress, 
                                             quality=selected_quality)
            print("\n--- All tasks complete! ---")
        except Exception as e:
            print(f"\n--- A critical error occurred during download: {e} ---")
        finally:
            # Safely re-enable the button from the main GUI thread
            self.root.after(0, self.download_button.config, {'state': 'normal', 'text': 'Download and Convert'})

    # Class to redirect print statements to the Tkinter Text widget
    class RedirectText:
        def __init__(self, text_widget):
            self.widget = text_widget

        def write(self, text):
            self.widget.insert(END, text)
            self.widget.see(END)  # Auto-scroll

        def flush(self):
            pass

if __name__ == "__main__":
    # Check for yt-dlp dependency first
    if not check_ytdlp():
        # Show a GUI error box if yt-dlp is missing
        root = Tk()
        root.withdraw()  # Hide the empty root window
        messagebox.showerror("Dependency Error", 
                           "yt-dlp not found.\nPlease install it with: pip install yt-dlp")
    else:
        root = Tk()
        app = App(root)
        root.mainloop()