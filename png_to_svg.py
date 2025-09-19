#!/usr/bin/env python3
"""
PNG to SVG Converter Script

This script converts PNG images to SVG format by embedding the PNG data
as a base64-encoded image element within an SVG container.

Usage:
    python png_to_svg.py input.png [output.svg]
    python png_to_svg.py --batch folder_path
"""

import os
import sys
import base64
import argparse
from pathlib import Path
from PIL import Image


def png_to_svg(png_path, svg_path=None, optimize_size=True):
    """
    Convert a PNG file to SVG format.
    
    Args:
        png_path (str): Path to input PNG file
        svg_path (str, optional): Path for output SVG file
        optimize_size (bool): Whether to optimize the output size
    
    Returns:
        str: Path to the created SVG file
    """
    png_path = Path(png_path)
    
    if not png_path.exists():
        raise FileNotFoundError(f"PNG file not found: {png_path}")
    
    if not png_path.suffix.lower() == '.png':
        raise ValueError(f"Input file must be a PNG: {png_path}")
    
    # Generate output path if not provided
    if svg_path is None:
        svg_path = png_path.with_suffix('.svg')
    else:
        svg_path = Path(svg_path)
    
    try:
        # Get image dimensions
        with Image.open(png_path) as img:
            width, height = img.size
            
            # Convert to RGB if necessary (removes transparency)
            if optimize_size and img.mode in ('RGBA', 'LA'):
                # Create a white background
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'RGBA':
                    background.paste(img, mask=img.split()[-1])  # Use alpha channel as mask
                else:
                    background.paste(img)
                img = background
        
        # Read and encode the PNG file
        with open(png_path, 'rb') as f:
            png_data = f.read()
            base64_data = base64.b64encode(png_data).decode('utf-8')
        
        # Create SVG content
        svg_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" 
     width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <title>{png_path.stem}</title>
  <image x="0" y="0" width="{width}" height="{height}" 
         xlink:href="data:image/png;base64,{base64_data}"/>
</svg>'''
        
        # Write SVG file
        with open(svg_path, 'w', encoding='utf-8') as f:
            f.write(svg_content)
        
        return str(svg_path)
    
    except Exception as e:
        raise RuntimeError(f"Error converting {png_path}: {str(e)}")


def batch_convert(folder_path, output_folder=None):
    """
    Convert all PNG files in a folder to SVG format.
    
    Args:
        folder_path (str): Path to folder containing PNG files
        output_folder (str, optional): Output folder path
    """
    folder_path = Path(folder_path)
    
    if not folder_path.exists():
        raise FileNotFoundError(f"Folder not found: {folder_path}")
    
    if not folder_path.is_dir():
        raise ValueError(f"Path is not a directory: {folder_path}")
    
    # Set output folder
    if output_folder is None:
        output_folder = folder_path / "svg_output"
    else:
        output_folder = Path(output_folder)
    
    output_folder.mkdir(exist_ok=True)
    
    # Find all PNG files
    png_files = list(folder_path.glob("*.png")) + list(folder_path.glob("*.PNG"))
    
    if not png_files:
        print(f"No PNG files found in {folder_path}")
        return
    
    print(f"Found {len(png_files)} PNG files to convert...")
    
    success_count = 0
    for png_file in png_files:
        try:
            output_path = output_folder / f"{png_file.stem}.svg"
            png_to_svg(png_file, output_path)
            print(f"✓ {png_file.name} -> {output_path.name}")
            success_count += 1
        except Exception as e:
            print(f"✗ Failed to convert {png_file.name}: {e}")
    
    print(f"\nConversion complete! {success_count}/{len(png_files)} files converted successfully.")


def get_file_size_mb(file_path):
    """Get file size in MB."""
    return os.path.getsize(file_path) / (1024 * 1024)


def main():
    parser = argparse.ArgumentParser(
        description="Convert PNG images to SVG format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s image.png                    # Convert single file
  %(prog)s image.png output.svg         # Convert with custom output name
  %(prog)s --batch ./images             # Convert all PNGs in folder
  %(prog)s --batch ./images --output ./svg_files  # Batch convert to specific folder
        """
    )
    
    parser.add_argument('input', nargs='?', help='Input PNG file or folder path')
    parser.add_argument('output', nargs='?', help='Output SVG file path (for single file conversion)')
    parser.add_argument('--batch', action='store_true', help='Batch convert all PNGs in input folder')
    parser.add_argument('--output-folder', '--output', dest='output_folder', 
                       help='Output folder for batch conversion')
    parser.add_argument('--no-optimize', action='store_true', 
                       help='Skip size optimization (preserve transparency)')
    
    args = parser.parse_args()
    
    if not args.input:
        parser.print_help()
        return
    
    try:
        if args.batch:
            batch_convert(args.input, args.output_folder)
        else:
            # Single file conversion
            output_path = png_to_svg(
                args.input, 
                args.output, 
                optimize_size=not args.no_optimize
            )
            
            # Print results
            input_size = get_file_size_mb(args.input)
            output_size = get_file_size_mb(output_path)
            
            print(f"✓ Conversion successful!")
            print(f"  Input:  {args.input} ({input_size:.2f} MB)")
            print(f"  Output: {output_path} ({output_size:.2f} MB)")
            
            if output_size > input_size * 1.5:
                print(f"  Note: SVG file is larger due to base64 encoding")
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
    