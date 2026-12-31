# Request to UAS Mandya / Bengaluru

Draft. Fill in what stands in [brackets]. Nothing has been sent. The 2,940 leaves and the pathologists are known only from the authors' page, github.com/ShakirKhurshid/pytorch-sugarcane.

## Letter
[Date]

To: The Head, [Department of Plant Pathology / Zonal Agricultural Research Station, V.C. Farm], Mandya

**Subject: Sugarcane leaf photos for testing a disease screening app for Karnataka farmers**

Respected Sir or Madam,

We are developing KRISHIQ, an app that helps sugarcane growers judge a leaf from a photo and tells them when to call an expert. It works without internet and answers questions in Kannada. It does not replace a laboratory or a field officer.

Our photos come mostly from Maharashtra. We have no photo from Karnataka on which an expert has named the disease, so we cannot say how well the app works here.

We understand that your university helped to collect 2,940 labelled sugarcane leaf photos from Mandya and nearby farms. We request:
1. a copy of these photos with their labels, or a part of them for testing only;
2. written permission that says what we may do with them (form below);
3. a short talk with a plant pathologist on which diseases matter most in Karnataka today.

We will credit your university as you wish and share the results with you before anyone else sees them.

Yours faithfully,
[Name, role, phone, e-mail]

## What we would like to receive
| Item | Form |
|---|---|
| Photos | original files, not resized, not edited, no added copies |
| List | CSV as in `dataset/annotations/templates/intake_photos.csv`: file, farm code, taluk, date, plant part, disease, named by |
| Farm codes | any code; we do not need names of farmers. Without them we cannot keep one farm out of training |
| Same plant | which photos show the same leaf or plant |

## Questions about the labels
1. What are the five diseases, and how was each one defined?
2. Who named them: a pathologist at the plant, from the photo, or with a laboratory test?
3. Did one person or several judge each leaf? What happened when they disagreed?
4. Can a leaf carry two diseases in your list?
5. Were red rot leaves confirmed in the cut cane?
6. Are some of the photos already published elsewhere?

## Permission form
Please tick. Each use needs its own yes.

| Use | Yes | No |
|---|---|---|
| Measure our model with the photos | ☐ | ☐ |
| Train our model with the photos | ☐ | ☐ |
| Release that model in a free app | ☐ | ☐ |
| Release that model in a paid product | ☐ | ☐ |
| Show single photos in reports or publications | ☐ | ☐ |
| Pass the photos on to others | ☐ | ☐ |

Credit to be given as: ______________ · Signed by, role, date: ______________
