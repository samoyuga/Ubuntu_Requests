import requests
import os
import hashlib
from urllib.parse import urlparse
import mimetypes

class UbuntuImageFetcher:
    def __init__(self):
        self.downloaded_hashes = set()
        self.create_directory()
        
    def create_directory(self):
        """Create directory for storing images if it doesn't exist"""
        os.makedirs("Fetched_Images", exist_ok=True)
        
        # Load existing image hashes to prevent duplicates
        if os.path.exists("Fetched_Images/download_log.txt"):
            with open("Fetched_Images/download_log.txt", "r") as f:
                for line in f:
                    self.downloaded_hashes.add(line.strip())
    
    def calculate_hash(self, content):
        """Calculate MD5 hash of image content for duplicate detection"""
        return hashlib.md5(content).hexdigest()
    
    def is_safe_file_type(self, response):
        """Check if the response content type is a safe image type"""
        content_type = response.headers.get('Content-Type', '').lower()
        safe_types = ['image/jpeg', 'image/png', 'image/gif', 'image/bmp', 'image/webp']
        return any(safe_type in content_type for safe_type in safe_types)
    
    def is_reasonable_size(self, response):
        """Check if the file size is reasonable (under 10MB)"""
        content_length = response.headers.get('Content-Length')
        if content_length and int(content_length) > 10 * 1024 * 1024:  # 10MB limit
            return False
        return True
    
    def get_filename(self, url, response):
        """Extract filename from URL or generate one based on content type"""
        parsed_url = urlparse(url)
        filename = os.path.basename(parsed_url.path)
        
        if not filename:
            # Generate filename based on content type
            content_type = response.headers.get('Content-Type', 'image/jpeg')
            extension = mimetypes.guess_extension(content_type) or '.jpg'
            filename = f"downloaded_image{extension}"
        
        return filename
    
    def download_image(self, url):
        """Download a single image from the given URL"""
        try:
            # Send HEAD request first to check headers
            head_response = requests.head(url, timeout=10, allow_redirects=True)
            head_response.raise_for_status()
            
            # Check if content is an image and of reasonable size
            if not self.is_safe_file_type(head_response):
                return f"✗ Unsafe file type: {url}"
            
            if not self.is_reasonable_size(head_response):
                return f"✗ File too large: {url}"
            
            # Now download the actual content
            response = requests.get(url, timeout=10, stream=True)
            response.raise_for_status()
            
            # Verify content type again with the actual response
            if not self.is_safe_file_type(response):
                return f"✗ Content type mismatch: {url}"
            
            # Read content in chunks to handle large files safely
            content = b''
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                # Check size during download to prevent memory issues
                if len(content) > 10 * 1024 * 1024:  # 10MB limit
                    return f"✗ File too large during download: {url}"
            
            # Check for duplicates
            content_hash = self.calculate_hash(content)
            if content_hash in self.downloaded_hashes:
                return f"✓ Already downloaded: {url} (duplicate)"
            
            # Save the image
            filename = self.get_filename(url, response)
            filepath = os.path.join("Fetched_Images", filename)
            
            # Ensure unique filename if file already exists
            counter = 1
            name, ext = os.path.splitext(filename)
            while os.path.exists(filepath):
                filename = f"{name}_{counter}{ext}"
                filepath = os.path.join("Fetched_Images", filename)
                counter += 1
            
            with open(filepath, 'wb') as f:
                f.write(content)
            
            # Record the hash to prevent future duplicates
            self.downloaded_hashes.add(content_hash)
            with open("Fetched_Images/download_log.txt", "a") as f:
                f.write(content_hash + "\n")
            
            return f"✓ Successfully fetched: {filename}\n  Saved to: {filepath}"
            
        except requests.exceptions.RequestException as e:
            return f"✗ Connection error for {url}: {e}"
        except Exception as e:
            return f"✗ An error occurred with {url}: {e}"
    
    def fetch_multiple_images(self, urls):
        """Download multiple images from a list of URLs"""
        results = []
        for url in urls:
            if url.strip():  # Skip empty URLs
                results.append(self.download_image(url.strip()))
        return results

def main():
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")
    print("Ubuntu philosophy: 'A person is a person through other persons.'")
    print("We connect to the work of others across the web with respect.\n")
    
    fetcher = UbuntuImageFetcher()
    
    # Get URLs from user
    input_text = input("Please enter image URLs (separated by commas or new lines):\n")
    
    # Parse URLs (handle both comma-separated and newline-separated)
    urls = [url for url in input_text.replace('\n', ',').split(',') if url.strip()]
    
    if not urls:
        print("No URLs provided. Exiting.")
        return
    
    print(f"\nProcessing {len(urls)} image(s)...\n")
    
    # Download images
    results = fetcher.fetch_multiple_images(urls)
    
    # Print results
    for result in results:
        print(result)
    
    print("\nConnection strengthened. Community enriched.")

if __name__ == "__main__":
    main()