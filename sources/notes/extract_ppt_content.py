#!/usr/bin/env python3
"""
PowerPoint Content Extractor for NSI Presentation
Extracts slides, text, and structure for speaking notes generation
"""

import sys
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
import json

def extract_slide_content(slide, slide_num):
    """Extract all text content from a slide"""
    slide_data = {
        'slide_number': slide_num,
        'title': '',
        'content': [],
        'notes': '',
        'bullet_points': [],
        'tables': [],
        'charts': []
    }
    
    # Extract title
    if hasattr(slide, 'shapes'):
        for shape in slide.shapes:
            if hasattr(shape, 'text'):
                if shape == slide.shapes.title:
                    slide_data['title'] = shape.text.strip()
                elif hasattr(shape, 'text_frame'):
                    # Extract bullet points and content
                    for paragraph in shape.text_frame.paragraphs:
                        if paragraph.text.strip():
                            level = paragraph.level
                            text = paragraph.text.strip()
                            slide_data['bullet_points'].append({
                                'level': level,
                                'text': text
                            })
                            slide_data['content'].append(text)
                            
            # Check for tables
            elif shape.shape_type == MSO_SHAPE_TYPE.TABLE:
                table_data = []
                table = shape.table
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    table_data.append(row_data)
                slide_data['tables'].append(table_data)
                
            # Check for charts
            elif shape.shape_type == MSO_SHAPE_TYPE.CHART:
                slide_data['charts'].append({
                    'type': 'chart',
                    'title': getattr(shape, 'name', 'Chart')
                })
    
    # Extract notes
    if hasattr(slide, 'notes_slide') and slide.notes_slide:
        notes_shape = slide.notes_slide.notes_text_frame
        if notes_shape:
            slide_data['notes'] = notes_shape.text.strip()
    
    return slide_data

def extract_presentation_content(file_path):
    """Extract all content from PowerPoint presentation"""
    try:
        prs = Presentation(file_path)
        presentation_data = {
            'total_slides': len(prs.slides),
            'slides': []
        }
        
        for i, slide in enumerate(prs.slides, 1):
            slide_content = extract_slide_content(slide, i)
            presentation_data['slides'].append(slide_content)
            
        return presentation_data
        
    except Exception as e:
        return {'error': f'Error processing presentation: {str(e)}'}

def generate_speaking_notes(presentation_data):
    """Generate structured speaking notes from presentation data"""
    if 'error' in presentation_data:
        return presentation_data
        
    speaking_notes = {
        'presentation_overview': {
            'total_slides': presentation_data['total_slides'],
            'estimated_duration': f"{presentation_data['total_slides'] * 2}-{presentation_data['total_slides'] * 3} minutes",
            'key_themes': []
        },
        'detailed_notes': []
    }
    
    for slide in presentation_data['slides']:
        slide_notes = {
            'slide_number': slide['slide_number'],
            'title': slide['title'],
            'key_points': slide['bullet_points'],
            'speaking_suggestions': [],
            'transition_notes': '',
            'technical_details': slide['content'],
            'visual_elements': {
                'tables': len(slide['tables']) > 0,
                'charts': len(slide['charts']) > 0
            }
        }
        
        # Generate speaking suggestions based on content
        if slide['title']:
            slide_notes['speaking_suggestions'].append(f"Introduce: '{slide['title']}'")
            
        for point in slide['bullet_points']:
            if point['level'] == 0:  # Main bullet points
                slide_notes['speaking_suggestions'].append(f"Emphasize: {point['text'][:50]}...")
            
        if slide['tables']:
            slide_notes['speaking_suggestions'].append("Reference table data - walk through key figures")
            
        if slide['charts']:
            slide_notes['speaking_suggestions'].append("Explain chart/diagram - highlight trends and insights")
            
        # Add transition note
        if slide['slide_number'] < presentation_data['total_slides']:
            slide_notes['transition_notes'] = f"Transition to slide {slide['slide_number'] + 1}"
            
        speaking_notes['detailed_notes'].append(slide_notes)
        
        # Extract key themes
        if slide['title']:
            speaking_notes['presentation_overview']['key_themes'].append(slide['title'])
    
    return speaking_notes

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 extract_ppt_content.py <path_to_pptx_file>")
        sys.exit(1)
        
    file_path = sys.argv[1]
    
    print("Extracting presentation content...")
    presentation_data = extract_presentation_content(file_path)
    
    if 'error' in presentation_data:
        print(f"Error: {presentation_data['error']}")
        sys.exit(1)
        
    print("Generating speaking notes...")
    speaking_notes = generate_speaking_notes(presentation_data)
    
    print("\n" + "="*80)
    print("NATIONAL SYSTEMS OF INNOVATION - SPEAKING NOTES")
    print("="*80)
    
    print(f"\nPresentation Overview:")
    print(f"• Total Slides: {speaking_notes['presentation_overview']['total_slides']}")
    print(f"• Estimated Duration: {speaking_notes['presentation_overview']['estimated_duration']}")
    print(f"• Key Themes: {len(speaking_notes['presentation_overview']['key_themes'])} main topics")
    
    print(f"\nKey Themes:")
    for i, theme in enumerate(speaking_notes['presentation_overview']['key_themes'], 1):
        print(f"{i}. {theme}")
    
    print("\n" + "="*80)
    print("DETAILED SLIDE-BY-SLIDE NOTES")
    print("="*80)
    
    for slide_note in speaking_notes['detailed_notes']:
        print(f"\n--- SLIDE {slide_note['slide_number']}: {slide_note['title']} ---")
        
        if slide_note['key_points']:
            print("\nKey Points:")
            for point in slide_note['key_points']:
                indent = "  " * point['level']
                print(f"{indent}• {point['text']}")
        
        if slide_note['speaking_suggestions']:
            print(f"\nSpeaking Suggestions:")
            for suggestion in slide_note['speaking_suggestions']:
                print(f"  → {suggestion}")
                
        if slide_note['visual_elements']['tables'] or slide_note['visual_elements']['charts']:
            print(f"\nVisual Elements:")
            if slide_note['visual_elements']['tables']:
                print("  📊 Contains tables - reference data points")
            if slide_note['visual_elements']['charts']:
                print("  📈 Contains charts - explain trends and insights")
                
        if slide_note['transition_notes']:
            print(f"\nTransition: {slide_note['transition_notes']}")
        
        print("-" * 60)
    
    # Save detailed data to JSON for further analysis
    with open('/Users/dietramoppelt/nsi_presentation_data.json', 'w') as f:
        json.dump({
            'raw_data': presentation_data,
            'speaking_notes': speaking_notes
        }, f, indent=2)
    
    print(f"\n✅ Complete presentation analysis saved to: /Users/dietramoppelt/nsi_presentation_data.json")