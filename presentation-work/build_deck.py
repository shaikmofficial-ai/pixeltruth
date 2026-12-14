import sys
sys.path.insert(0,'.test-deps')
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
r=Presentation();r.slide_width=Inches(13.333);r.slide_height=Inches(7.5)
NAVY='10233D';BLUE='246AA6';GRAY='536477';WHITE='FFFFFF';PALE='D5E4F2'
def text(s,x,y,w,h,t,size=22,color=NAVY,bold=False):
 sh=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.word_wrap=True
 tf.margin_left=tf.margin_right=0;tf.margin_top=tf.margin_bottom=0
 for i,line in enumerate(t.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.font.name='Aptos';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color);p.space_after=Pt(12)
 return sh
def slide(title,subtitle='',dark=False):
 s=r.slides.add_slide(r.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor.from_string(NAVY if dark else WHITE)
 text(s,.65,.42,12,.3,'PIXEL-X  /  PROJECT REVIEW',11,PALE if dark else BLUE,True)
 text(s,.65,1.02,12,1.0,title,34,WHITE if dark else NAVY,True)
 if subtitle:text(s,.65,2,12,.65,subtitle,18,PALE if dark else GRAY)
 text(s,.65,7.05,12,.2,f'PIXEL-X     •     {len(r.slides):02}',10,PALE if dark else GRAY)
 return s
def cols(title,sub,items):
 s=slide(title,sub)
 width=11.8/len(items)
 for i,(h,b) in enumerate(items):
  x=.65+i*width
  text(s,x,3, width-.4,.75,h,24,BLUE,True)
  text(s,x,3.95,width-.4,2.7,b,21)
 return s
def rows(title,sub,items):
 s=slide(title,sub)
 step=3.8/len(items)
 for i,(h,b) in enumerate(items):
  y=2.9+i*step
  text(s,.65,y,3.1,step-.1,h,20,BLUE,True);text(s,4,y,8.5,step-.1,b,20)
 return s
s=slide('PIXEL-X','',True)
text(s,.65,2.55,11.6,1.6,'AI-generated image\nand video detection',42,WHITE,True)
text(s,.65,4.55,10,1,'Pretrained detectors with interpretable scores\nand evidence for media review',23,PALE)
text(s,.65,6.05,12,.65,'C. Niveditha  ·  231061101412\nNaghiba Shaghida S  ·  231061101396',17,WHITE)
cols('A score is useful when its evidence is visible','Project overview',[('Analyze','Upload an image or video. Run the configured pretrained detectors.'),('Inspect','Review model scores, image heuristics, sampled faces and temporal measurements.'),('Decide','Use calibrated verdicts where available. Otherwise, the system reports Uncertain.')])
cols('New generators challenge existing detectors','Problem statement',[('Different manipulations','Face swaps modify existing footage. Fully generated videos synthesize entire scenes.'),('Changing conditions','Compression, lighting and unfamiliar generators can change detector performance.'),('Our objective','Make detection results accessible and explain the evidence and uncertainty behind them.')])
rows('Research foundations','Published methods motivate the design and evaluation',[('MesoNet · 2018','Afchar et al., WIFS. Compact CNNs for facial video forgery detection.'),('FaceForensics++ · 2019','Rössler et al., ICCV. Facial manipulation benchmark with compression conditions.'),('CNN detection · 2020','Wang et al., CVPR. Studied generalization from one GAN to other generators.'),('Frequency analysis · 2020','Frank et al., ICML. Studied DCT artifacts in GAN images. Our image code uses an FFT heuristic.')])
cols('What the application implements','PixelTruth is the application behind the PIXEL-X project',[('Image workflow','Single and batch uploads\nDetector / FFT / EXIF breakdown\nGradient saliency\nPDF report'),('Video workflow','Upload and preview\nSampled-frame timeline\nPer-model scores and agreement\nTemporal measurements'),('Evaluation tools','Configurable detector registry\nLabelled-data benchmarking\nJSON and CSV output\nVideo threshold calibration')])
rows('Image scoring combines three signals','Default weights are configurable and normalized',[('80% · Detector','Each enabled pretrained model uses its own image processor and label mapping. Model scores form a weighted ensemble.'),('15% · FFT','Our frequency analysis code measures patterns in the image spectrum.'),('5% · EXIF','Our metadata code inspects available camera and image tags.'),('Current verdict','The image score mixture remains Uncertain pending calibration of that combined score.')])
rows('Video scoring follows sampled faces','A weighted model score is calculated for each analyzed sample',[('Sample','About 2 frames per second, capped at 30 evenly spaced frames.'),('Detect','Select the largest face with a 20% margin. MediaPipe is optional, with Haar fallback.'),('Predict','Each detector receives its configured face crop or full frame. Apply its own preprocessing.'),('Aggregate','Average weighted frame scores. Require at least five face-bearing samples. Apply matching calibrated thresholds.')])
cols('Temporal measurements add context','These measurements are shown alongside the model score',[('Score variance','Measures how much ensemble scores vary across sampled frames.'),('Face flicker','Measures motion-compensated grayscale differences between consecutive sampled face crops.'),('Flow inconsistency','Measures forward/backward optical-flow disagreement around the sampled face.')])
r.slides[-1].notes_slide.notes_text_frame.text='Temporal measurements are descriptive and uncalibrated. They do not change the model probability. Lighting, motion, compression, crop changes and identity switches can affect them. Samples are not every source frame.'
rows('Model provenance and configuration','All detector weights come from pretrained Hugging Face repositories',[('Default enabled','prithivMLmods/Deep-Fake-Detector-v2-Model\nApache-2.0 · face input · approximately 343 MB'),('Candidate · disabled','Ateeqq/ai-vs-human-image-detector\nApache-2.0 · approximately 372 MB'),('Candidate · disabled','dima806/ai_vs_real_image_detection\nApache-2.0 · approximately 343 MB'),('Candidate · disabled','Organika/sdxl-detector\nCC BY-NC 3.0 · noncommercial · approximately 347 MB')])
r.slides[-1].notes_slide.notes_text_frame.text='All listed processors use RGB 224x224 input. Each model has an enable switch, weight, revision and input scope. Candidate metadata has been verified. Candidate runtime and accuracy evaluation remain pending. The team did not train these detector weights.'
cols('Our contribution is the application pipeline','The project integrates pretrained inference with analysis and reporting',[('Backend','FastAPI endpoints\nModel registry and weighted scoring\nOpenCV video processing\nReport generation'),('Frontend','React / Vite interface\nUpload and preview\nInteractive score timelines\nModel status and provenance'),('Analysis tooling','FFT and EXIF heuristics\nTemporal measurements\nGradient saliency integration\nBenchmark and calibration scripts')])
s=slide('A reported miss motivates evaluation','Earlier single-detector setup · user-reported example')
text(s,.65,3,4,1.25,'25%',72,BLUE,True)
text(s,.65,4.35,4,1.15,'AI score on a generated\n10-second face video',22)
text(s,5,3,7.5,2.6,'The Veo-generated clip received “Likely Authentic” under the earlier setup.\nThis observation motivates testing on newer generators and adding a calibrated uncertainty band.',25)
text(s,5,6,7.5,.5,'Clip reproduction and held-out evaluation remain pending.',17,GRAY)
rows('Evaluation is the next evidence milestone','Held-out accuracy has not yet been measured for this application',[('Labelled inputs','Images in real/ and ai/. Videos in real_video/ and ai_video/.'),('Per-model results','Accuracy, precision, recall, F1, ROC-AUC and inference time per frame. Include counts and skipped samples.'),('Calibration split','Select video thresholds from labelled calibration data. Validate on a separate held-out split.'),('Report uncertainty','Record the proportion of Uncertain verdicts. Reevaluate when models, weights or input scopes change.')])
cols('Limitations and next steps','Current behavior supports review with explicit uncertainty',[('Generalization','Veo, Sora and other newer generators may still be missed. Evaluate diverse real and generated footage.'),('Video coverage','Largest-face sampling does not track identity. Small faces, compression and motion can affect results.'),('Validation priorities','Benchmark candidates on the test set. Validate thresholds, CPU timing and deployment memory usage.')])
rows('References','Research and model documentation',[('Research papers','MesoNet — arxiv.org/abs/1809.00888\nFaceForensics++ — arxiv.org/abs/1901.08971\nWang et al. — arxiv.org/abs/1912.11035\nFrank et al. — proceedings.mlr.press/v119/frank20a.html'),('Hugging Face repositories','prithivMLmods/Deep-Fake-Detector-v2-Model\nAteeqq/ai-vs-human-image-detector\ndima806/ai_vs_real_image_detection\nOrganika/sdxl-detector')])
r.save('PIXEL_X_Project_Presentation.pptx')
print('Created',len(r.slides),'slides')
