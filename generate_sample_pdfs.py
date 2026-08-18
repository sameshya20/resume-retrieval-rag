import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

def create_resume_pdf(filename, name, title, summary, experience, skills):
    os.makedirs("resumes", exist_ok=True)
    filepath = os.path.join("resumes", filename)
    doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        name='TitleStyle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor='#1a365d', # Dark blue
        alignment=TA_CENTER
    )
    subtitle_style = ParagraphStyle(
        name='SubtitleStyle',
        parent=styles['Heading3'],
        fontName='Helvetica-Oblique',
        fontSize=14,
        leading=18,
        textColor='#4a5568', # Slate gray
        alignment=TA_CENTER
    )
    section_heading = ParagraphStyle(
        name='SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor='#2b6cb0', # Medium blue
        spaceBefore=12,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        name='BodyStyle',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor='#2d3748' # Dark gray
    )
    
    story = []
    story.append(Paragraph(name, title_style))
    story.append(Paragraph(title, subtitle_style))
    story.append(Spacer(1, 12))
    
    story.append(Paragraph("Professional Summary", section_heading))
    story.append(Paragraph(summary, body_style))
    story.append(Spacer(1, 10))
    
    story.append(Paragraph("Experience", section_heading))
    for exp in experience:
        story.append(Paragraph(f"<b>{exp['role']}</b> at {exp['company']} ({exp['years']})", body_style))
        story.append(Paragraph(exp['details'], body_style))
        story.append(Spacer(1, 6))
    
    story.append(Paragraph("Skills", section_heading))
    story.append(Paragraph(", ".join(skills), body_style))
    
    doc.build(story)
    print(f"Created resume: {filepath}")

def main():
    # 1. John Doe (Python & FastAPI)
    create_resume_pdf(
        "resume_john_doe.pdf",
        "John Doe",
        "Software Engineer - Python Developer",
        "Dynamic and results-driven Software Engineer with 4+ years of professional experience specializing in Python backend development. Proven track record of designing, building, and deploying robust RESTful APIs using FastAPI. Strong expertise in SQL databases, database optimization, docker containers, and microservices architecture.",
        [
            {
                "role": "Backend Python Developer",
                "company": "TechCorp Solutions",
                "years": "2024 - Present",
                "details": "Lead developer for core backend API services. Built high-performance async APIs using FastAPI and SQL. Optimized database queries in PostgreSQL, reducing API latency by 30%. Implemented secure REST API endpoints and handled user authentication."
            },
            {
                "role": "Software Engineer (Python)",
                "company": "CloudSoft Systems",
                "years": "2022 - 2024",
                "details": "Developed and maintained Python automation scripts for cloud deployments. Worked closely with frontend developers to design RESTful API payloads. Wrote unit tests using pytest to achieve 90% code coverage."
            }
        ],
        ["Python", "FastAPI", "REST APIs", "SQL", "PostgreSQL", "Docker", "Git", "Postman", "Pytest", "Linux"]
    )
    
    # 2. Priya Sharma (Machine Learning / Data Scientist)
    create_resume_pdf(
        "resume_priya_sharma.pdf",
        "Priya Sharma",
        "Machine Learning Engineer & Data Scientist",
        "Passionate Machine Learning Engineer with 3 years of hands-on experience building, training, and deploying predictive models. Proficient in Python, machine learning workflows, NLP, and deep learning libraries including Scikit-Learn and TensorFlow. Experienced in conducting statistical data analysis and writing complex SQL queries to extract data insights.",
        [
            {
                "role": "Machine Learning Engineer",
                "company": "AI Innovations Lab",
                "years": "2023 - Present",
                "details": "Developed and deployed Natural Language Processing (NLP) models for sentiment analysis of customer reviews. Created machine learning pipeline for demand forecasting with Scikit-learn, increasing prediction accuracy by 15%."
            },
            {
                "role": "Data Scientist / Analyst",
                "company": "DataInsights Corp",
                "years": "2021 - 2023",
                "details": "Analyzed large datasets using Pandas, NumPy, and SQL. Built interactive dashboards to report monthly metrics. Created basic classification models to predict user churn rates."
            }
        ],
        ["Python", "Machine Learning", "Scikit-Learn", "TensorFlow", "NLP", "SQL", "Pandas", "NumPy", "Data Visualization", "Git"]
    )
    
    # 3. Jane Smith (Frontend Developer)
    create_resume_pdf(
        "resume_jane_smith.pdf",
        "Jane Smith",
        "Lead Frontend Developer",
        "Creative and detail-oriented Lead Frontend Developer with 5+ years of experience crafting highly responsive and accessible user interfaces. Expert in modern JavaScript frameworks, specifically React, and proficient in CSS, HTML5, and utility-first CSS frameworks like Tailwind CSS. Strong believer in modular UI design and excellent user experience.",
        [
            {
                "role": "Lead Frontend Engineer",
                "company": "WebStudio Interactive",
                "years": "2023 - Present",
                "details": "Architected and built a new single-page application using React and Tailwind CSS. Implemented responsive design across all devices, increasing mobile traffic engagement. Collaborated with UI/UX designers to implement design systems."
            },
            {
                "role": "Frontend Developer",
                "company": "AppWorks LLC",
                "years": "2021 - 2023",
                "details": "Developed reusable UI component library using React, HTML, and CSS. Optimized frontend load times by 40% through code splitting and asset compression. Integrated REST APIs into the React application."
            }
        ],
        ["React", "JavaScript", "HTML", "CSS", "Tailwind CSS", "Responsive Design", "Git", "Webpack", "UI/UX", "REST API integration"]
    )

    # 4. Alex Mercer (DevOps Engineer)
    create_resume_pdf(
        "resume_alex_devops.pdf",
        "Alex Mercer",
        "DevOps & Cloud Infrastructure Engineer",
        "Senior DevOps Engineer with 6+ years of experience automating cloud infrastructure, building resilient CI/CD pipelines, and managing containerized workloads in AWS. Expert in Infrastructure as Code (IaC) using Terraform, container orchestration with Kubernetes, and configuration management.",
        [
            {
                "role": "Lead DevOps Engineer",
                "company": "CloudOps Solutions",
                "years": "2023 - Present",
                "details": "Architected AWS environments using Terraform. Automated deployments with Jenkins and GitLab CI/CD. Managed container orchestration across multiple Kubernetes clusters."
            },
            {
                "role": "Systems Engineer / DevOps",
                "company": "InfraTech Corp",
                "years": "2020 - 2023",
                "details": "Wrote Ansible playbooks for system configurations. Implemented centralized logging using ELK Stack. Managed Docker containers for microservices deployment."
            }
        ],
        ["DevOps", "AWS", "Docker", "Kubernetes", "Terraform", "CI/CD", "Jenkins", "Ansible", "Linux", "Bash", "Git", "CloudFormation"]
    )

    # 5. Sam Ryder (iOS Developer)
    create_resume_pdf(
        "resume_sam_mobile.pdf",
        "Sam Ryder",
        "Mobile Application Developer (iOS/Swift)",
        "Dedicated Mobile Developer with 4 years of experience crafting premium iOS applications. Proficient in Swift, SwiftUI, and UIKit. Experienced in publishing apps to the Apple App Store, handling Apple developer certificates, and integrating REST APIs.",
        [
            {
                "role": "iOS Developer",
                "company": "MobileFirst Studios",
                "years": "2024 - Present",
                "details": "Developed and maintained Swift/SwiftUI consumer mobile apps. Redesigned app user interfaces for iOS 17 features. Integrated RESTful endpoints and core data services."
            },
            {
                "role": "iOS Developer",
                "company": "AppFlow Systems",
                "years": "2022 - 2024",
                "details": "Optimized iOS app performance, reducing start times by 20%. Wrote network protocols and handled core frameworks including UIKit and CocoaTouch."
            }
        ],
        ["Swift", "iOS", "SwiftUI", "UIKit", "Xcode", "Cocoapods", "REST API", "Git", "Mobile Design", "App Store Connect"]
    )

    # 6. Chris Vance (Cyber Security Analyst)
    create_resume_pdf(
        "resume_chris_security.pdf",
        "Chris Vance",
        "Cyber Security Analyst & Penetration Tester",
        "Analytical Cyber Security Specialist with 5 years of experience in network security, threat assessment, penetration testing, and vulnerability management. Deep knowledge of security baselines, Metasploit, Wireshark, and cryptographic protocols. Certified CISSP and CEH.",
        [
            {
                "role": "Senior Security Analyst",
                "company": "SecureNet Consulting",
                "years": "2023 - Present",
                "details": "Conducted network penetration testing and vulnerability scans. Implemented security information and event management (SIEM) systems. Led incident response procedures."
            },
            {
                "role": "Cyber Security Specialist",
                "company": "CyberShield Labs",
                "years": "2021 - 2023",
                "details": "Configured enterprise firewalls and intrusion prevention systems. Monitored network traffic logs using Wireshark to locate suspicious activities."
            }
        ],
        ["Cyber Security", "Penetration Testing", "Network Security", "Vulnerability Assessment", "Wireshark", "Metasploit", "Firewalls", "Cryptography", "CISSP", "CEH", "Linux"]
    )

    # 7. Taylor Ellis (UI/UX Designer)
    create_resume_pdf(
        "resume_taylor_designer.pdf",
        "Taylor Ellis",
        "UI/UX & Product Designer",
        "Creative and user-centered Product Designer with 5+ years of experience designing elegant, intuitive digital interfaces. Expert in Figma, Adobe Creative Suite, user research, wireframing, and interactive prototyping. Passionate about translating complex user tasks into simple workflows.",
        [
            {
                "role": "UI/UX Designer",
                "company": "PixelPerfect Agency",
                "years": "2023 - Present",
                "details": "Created responsive web and mobile designs in Figma. Conducted user testing and research sessions. Established visual design systems and component libraries."
            },
            {
                "role": "UX Researcher & Designer",
                "company": "StudioFlow Solutions",
                "years": "2021 - 2023",
                "details": "Mapped user journeys and designed wireframes/interactive prototypes. Executed user interviews to identify UX pain points and build layout solutions."
            }
        ],
        ["UI/UX", "Product Design", "Figma", "Adobe XD", "User Research", "Wireframing", "Prototyping", "Visual Design", "User Testing", "Collaboration"]
    )

    # 8. Morgan Stark (QA Automation Engineer)
    create_resume_pdf(
        "resume_morgan_qa.pdf",
        "Morgan Stark",
        "QA Automation Engineer",
        "Detail-oriented QA Automation Engineer with 4 years of experience building and executing automated test frameworks for web applications. Proficient in PyTest, Selenium WebDriver, JIRA, and CI/CD automation pipelines. Strong advocate for regression testing and BDD.",
        [
            {
                "role": "Lead QA Automation Engineer",
                "company": "TestLabs Solutions",
                "years": "2023 - Present",
                "details": "Built Python-based automation frameworks using Selenium WebDriver and PyTest. Integrated automation suites with Jenkins pipelines. Tracked defects and bug lifecycles in JIRA."
            },
            {
                "role": "QA Test Engineer",
                "company": "SoftCheck Services",
                "years": "2022 - 2023",
                "details": "Conducted automated and manual regression tests. Wrote test cases, requirements matrices, and test summary reports."
            }
        ],
        ["QA Automation", "Test Automation", "Selenium", "PyTest", "JIRA", "Python", "Manual Testing", "Regression Testing", "CI/CD", "Git"]
    )

if __name__ == "__main__":
    main()
