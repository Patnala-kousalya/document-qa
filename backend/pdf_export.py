from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib import colors
from datetime import datetime
import os
import tempfile

class PDFExporter:
    """Generate PDF from conversation history"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._add_custom_styles()
    
    def _add_custom_styles(self):
        """Add custom paragraph styles"""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=30,
            alignment=1  # Center
        ))
        
        self.styles.add(ParagraphStyle(
            name='UserMessage',
            parent=self.styles['Normal'],
            fontSize=11,
            leftIndent=20,
            rightIndent=20,
            spaceAfter=12,
            textColor=colors.HexColor('#0066cc'),
            backColor=colors.HexColor('#e6f2ff'),
            borderColor=colors.HexColor('#0066cc'),
            borderWidth=1,
            borderPadding=10
        ))
        
        self.styles.add(ParagraphStyle(
            name='AssistantMessage',
            parent=self.styles['Normal'],
            fontSize=11,
            leftIndent=20,
            rightIndent=20,
            spaceAfter=12,
            textColor=colors.HexColor('#333333'),
            backColor=colors.HexColor('#f5f5f5'),
            borderColor=colors.HexColor('#999999'),
            borderWidth=1,
            borderPadding=10
        ))
    
    def export_session(self, session: dict) -> str:
        """Export session to PDF file"""
        # Create temporary PDF
        temp_dir = tempfile.gettempdir()
        pdf_path = os.path.join(temp_dir, f"session_{session['session_id']}.pdf")
        
        # Create PDF document
        doc = SimpleDocTemplate(
            pdf_path,
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.75*inch,
            bottomMargin=0.75*inch,
        )
        
        # Build content
        story = []
        
        # Title
        title = Paragraph("Conversation Export", self.styles['CustomTitle'])
        story.append(title)
        
        # Session info
        session_id = session.get('session_id', 'Unknown')
        created_at = session.get('created_at', 'Unknown')
        total_tokens = session.get('total_tokens', 0)
        
        info_text = f"<b>Session ID:</b> {session_id}<br/><b>Date:</b> {created_at}<br/><b>Total Tokens Used:</b> {total_tokens}"
        story.append(Paragraph(info_text, self.styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # Add messages
        history = session.get('history', [])
        for message in history:
            role = message.get('role', 'unknown')
            content = message.get('content', '')
            
            # Clean content for PDF
            content = content.replace('<', '&lt;').replace('>', '&gt;')
            
            if role == 'user':
                label = "<b>User:</b> "
                style = self.styles['UserMessage']
            else:
                label = "<b>Assistant:</b> "
                style = self.styles['AssistantMessage']
            
            message_text = label + content
            story.append(Paragraph(message_text, style))
            story.append(Spacer(1, 0.2*inch))
        
        # Footer
        story.append(Spacer(1, 0.3*inch))
        footer_text = f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        story.append(Paragraph(footer_text, self.styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        return pdf_path
