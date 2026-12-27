# Origins and use

- [morphstage](https://github.com/proofgauge/morphstage/tree/b33712c8facedd6fec6c865a086f899a95612d4a) and these source files use the included MIT license. Preserve the copyright and license notice with substantial copies.
- [Google GNM Body 4.0](https://github.com/google/GNM/blob/main/gnm/shape/README_BODY.md) uses the head topology shared with GNM Head. These scripts read its local morphstage export, select the face, cranium and neck, change shapes, add expressions, meshes, loop UVs and new procedural maps. No GNM weights, vertex arrays or portraits are in this source branch. [Apache-2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE) applies to GNM. For redistribution of derived model data, include the license, retain relevant copyright, attribution and NOTICE text if supplied, and mark changed files. No endorsement or trademark rights.
- NumPy (BSD-3-Clause) provides array math. Blender 4.5.9 with Cycles (Blender GPL, Cycles Apache-2.0) runs separately for CPU proofs. Blender scripts portrait.py, gallery.py, stage.py, strandfit.py, fit_hair.py, look.py, temple.py, uncovered.py, inspect_teeth.py and clothed.py may also be used under GPL-3.0-or-later. No third-party binaries are bundled. FFmpeg assembled local proofs only.

## Reading used for the base system

The following are published references, not redistributable components. Their respective owners retain rights. Only concepts are used. No photographs, scans of real people, paper figures, source code from the articles, brush packs, trained image generators or texture datasets were used.

- Henrik Wann Jensen, Stephen Marschner, Marc Levoy and Pat Hanrahan, [A Practical Model for Subsurface Light Transport](https://graphics.stanford.edu/papers/bssrdf/). Separate surface roughness from the broader red component of scattered light. The preview uses the Cycles subsurface approximation, not a reproduction of this solver.
- Pascal Bérard et al., [High-Quality Capture of Eyes](https://la.disneyresearch.com/publication/high-quality-capture-of-eyes/). Differentiate the iris, pupil, limbus, sclera and the bulge at the front of the globe. Here the wet surface is integrated into an opaque shell. No refraction scan is implied.
- Stephen Marschner et al., [Light Scattering from Human Hair Fibers](https://www.graphics.stanford.edu/papers/hair/). Tangential sheen and warm variation in backlit locks. The preview uses anisotropic ribbons, not the full fibre BSDF.
- C. Ziering and M. Krenitsky, [The Ziering whorl classification of scalp hair](https://pubmed.ncbi.nlm.nih.gov/12859380/). Direction changes near an offset crown.
- Proko, [How to Draw Hair](https://www.proko.com/course-lesson/how-to-draw-hair/), and Marco Bucci, [Painting the Head from Imagination](https://www.proko.com/lesson/painting-the-head-from-imagination-lighting-without-reference-with-marco-bucci/). Group silhouette, lock and detail. Separate the planes around the orbit, cheek and nose.

## Portrait studies for v2

The Metropolitan Museum of Art identifies the following works as Public Domain. These are observational references only. No museum image, sampled pixel, traced contour or texture appears in the assets. The actors combine independent choices of silhouette, skin tone, light and grooming. The dates include second-century works, so the paintings are visual analogues for this first-century setting.

- [Thin-faced man with a beard](https://www.metmuseum.org/art/collection/search/547856) and [Man with a mole](https://www.metmuseum.org/art/collection/search/547857). Compare how the plane at the inner eye changes into the bridge and how shadow under the cheek separates from a soft beard edge.
- [Young woman in red](https://www.metmuseum.org/art/collection/search/547860) and [Elderly woman](https://www.metmuseum.org/art/collection/search/547859). Compare brow, temple, jaw-to-neck transition and restrained warm forehead tones.

The cast is fictional. Place names are narrative settings, not reconstructions or claims of demographic accuracy. No member of the cast is a named historical person.

## Additions in Head v3

The crown geometry, blend curves, procedural hairstyle paths, modular casting table, strand contact solver and three resolutions are authored for this project. No extra scanned faces, photographs, sound, pretrained models or private comparison material are required. The test garments are generated separately by [Morphstage delivery-v5](https://github.com/proofgauge/morphstage/tree/8938843a145a4de63bac59687b7c3638ef97249d) with its own GNM export. The source license is MIT. Generated head meshes are modified GNM data. Keep the Apache license and notices with those meshes.

## Head v4 measurement notes

The source license covers our software. The following data attributions and terms are separate.

- NIST, [Reference Data Set of Human Skin Reflectance](https://doi.org/10.18434/M38597), with the [measurement description](https://www.nist.gov/publications/reference-data-set-human-skin-reflectance) and [NIST terms for data](https://www.nist.gov/open/license). We acknowledge the US National Institute of Standards and Technology. This is an independent modification dated 2026-12-26 UTC. The NIST material is provided as is without warranty or endorsement. Its data terms allow use, modification and distribution. Preserve attribution and identify changes. We used the mean of the measurements for each of 100 inner forearm samples from the [published numeric file](https://opendata.nist.gov/1832_Data_JResNIST_skinrefl%20v3.txt). The reference numbers in our tables refer to spectral columns only. They do not associate an actor with a participant.
- International Commission on Illumination, Vienna, [CIE 1931 colour-matching functions, 2 degree observer](https://doi.org/10.25039/CIE.DS.xvudnb9b) and [CIE standard illuminant D65](https://doi.org/10.25039/CIE.DS.hjfjmt59). [Observer metadata](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv_metadata.json) and [D65 metadata](https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv_metadata_v2.json). Both datasets credit CIE and use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). We use the same license for the derived colour table measured.csv and the calculated swatch data in the other tables. Retain attribution, the license link and notes about modifications when sharing this material. Share adaptations of the palette under the same terms.
- To rebuild, put the NIST text in data/reflectance.txt, the [observer](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv) in data/observer.csv and [D65](https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv) in data/day.csv. Run `python measure.py data check.csv`. The converter verifies file digests and column headers. It interpolates reflectance and illuminant power on the 360–830 nm grid at 1 nm, computes normalized tristimulus values under D65, converts to CIELAB and rounded sRGB, then sorts by L*. The raw source files are external. No channel is independently randomized to make skin colours. These reference swatches guide base pigment only. They are neither measured facial albedos nor a population distribution for the eastern Mediterranean. Rendering, local blood flow, beard shadow and illumination still affect pixel colours.
- I. Tuncer, [Face anthropometry of Turkish population](https://dergipark.org.tr/tr/download/article-file/1130896), sex-specific statistics on PDF page 4. We used descriptive statistics for inner eye spacing, nose breadth, mouth width and vertical ear length to screen extreme proposals for the additional cast. This is a modern, young adult sample of 54 men and 39 women. The four GNM landmark pairs are approximations. The 2.45 standard deviation cutoff, 54–71.5 mm eye-centre bounds and separation tests are production choices. The study does not establish historical or individual appearance. We include no scans, images or reproduced tables.

The hairstyles, eyelid and cheek changes, and animated folds are procedural. No generated images or private comparison files were used as assets. The actor codes are fictional. The review images and interactive trial remain outside the source branches.

## Head v5

The same measured triplets supply the starting swatches. The sun parameter, spatial absorption, small pigment and perfusion variations, stubble, age-dependent relief, and cast balance are original art direction. They are not measured facial reflectances, medical findings, or a historical survey. All characters are fictional. The eyelid lining, dental arch, wet tissue, strand fits and local skin refinement are procedural modifications of the original head pipeline. No new third-party images, models, or personal comparison material are distributed.

## Head v6 · 立体点の比較資料

[norms.csv](norms.csv) では集計された平均値と標準偏差だけを使用しました。出典を以下の記号で記録しています。各資料の著作権と利用条件は各著者・刊行元に帰属します。この枝ではスキャン、個人記録、写真や図表の複製を配布しません。

- **EG3** [Facial Anthropometry and Analysis in Egyptian Women](https://pmc.ncbi.nlm.nih.gov/articles/PMC9116947/)。表3。エジプトの女性300人、18〜50歳。顔幅、下顎幅、眼、口、鼻、下顔面高、左右の下顎角。
- **TR3** [Face anthropometry of Turkish population](https://dergipark.org.tr/tr/download/article-file/1130896#page=4)。表3。トルコの若年成人、男性54人、女性39人。男女の上・中顔面高、男性の下顔面高と鼻幅、口幅。
- **TRorbit** [Measurements of soft tissue orbits in Turkish young adults](https://pubmed.ncbi.nlm.nih.gov/12819951/)。男性228人、18〜25歳。男性の目頭間と目尻間、右眼の長さ。左眼にも同じ基準を使った。
- **US1** [An Assessment of Critical Anthropometric Dimensions for Predicting the Fit of a Half-Mask Respirator](https://stacks.cdc.gov/view/cdc/204122/cdc_204122_DS1.pdf#page=3)。Oestenstad & Perkins、表I。男性38人の頬骨幅と下顎幅。cm 表記を10倍し mm に換算。
- **SA** [Cephalometric measurements of a Saudi adult sample according to Jarabak’s analysis](https://faculty.ksu.edu.sa/sites/default/files/cephalometric_measurements_of_a_saudi_adult_sample_accordingto_jarabaks_analysis_0.pdf#page=3)。男性31人、側面X線の Ar–Go–Me。表面の近似点との差が大きくなりうる項目。
- **SP1 / SP2** [Spradley et al. · Anteroposterior soft-tissue contour of the lower face](https://www.learncco.com/wp-content/uploads/2022/01/Asessment-or-the-anterioposterior-soft-tissue-contour-Spradley.pdf#page=8)。Spradley ほか。表Iは男性25人、表IIは女性25人。自然頭位の鼻下点を通る鉛直線から上唇、下唇、あご先まで。前方が正。

異なる現代の標本を組み合わせた造形上の目安です。対象年代の人口推計や医学的診断には使えません。特に高齢者、薄毛の生え際、頬骨・下顎角の触診位置、下顎の関節位置、姿勢の個人差には誤差が伴います。角度の基準線や撮影法は論文ごとに異なります。女性のエジプト測定は論文の左右の下顎角に、男性は側面X線の下顎角に照らしていますが、どちらもモデル上では耳前・下顎角・あご下端の表面近似点で統一しました。

## Head v7

上記の v6 と同じ比較資料、同じ測定点を使いました。spread.csv は架空の36人についての男女別集計です。表の source は上の文献記号に対応します。左右の目の長さを別に集計します。古代の人物像を測った値は含まれません。

頬と下顎の接続、眼窩の広がり、目頭の小さな面は、この配役向けに追加した形です。実在の顔に合わせた変形や、第三者の画像から取得した表面は使っていません。GNM 由来の形を配布するときは元ライセンスと変更内容の表示を保持してください。

## Head v8 · 額、眼窩、鼻、口元をつなぐ形

- [Sexual dimorphism and regional variation in human frontal bone inclination measured via digital 3D models](https://pubmed.ncbi.nlm.nih.gov/29073532/) 抄録。眉間を含む傾斜とその上の額の傾斜、標本ごとの差を区別しています。眉弓の後退と上側の丸みを別々の範囲にしました。
- [Sexual dimorphism in the facial morphology of adult humans](https://pubmed.ncbi.nlm.nih.gov/26617056/) 抄録、18〜35歳の成人200人の顔表面。鼻先の突出、頬の高さと下顔面の比率について参照しました。
- [Bannister ほか、論文27ページの表1と表2](https://escholarship.org/content/qt9789f42q/qt9789f42q_noSplash_4921bcd738f87b1a5a45a59c5c9917f3.pdf#page=4)。鼻底、下顔面と唇の測定を読み分けました。鼻下と鼻先の間の空間距離と、今回調整する前後軸上の差は別の量です。
- [Sexual dimorphism of facial appearance in ageing human adults](https://pubmed.ncbi.nlm.nih.gov/26548377/) 抄録。年を重ねても顔全体が同じ率で変わるとは限らないため、頬の高さと額のしわを分け、50歳と70歳にも同じ検査をしました。

上は現代の異なる集団を調べた研究です。形を決める際の参考とし、文献の写真・図・頭蓋データは取り込んでいません。文献の図版等の権利は各権利者にあります。配役別の眉の量、鼻の17％、眉弓の1.5 mm、唇の13％と0.9 mm は今回の演出指定です。医学的な閾値、性別判定の規則、古代の人々の標準値としては扱いません。16項目の範囲は上記 v6 の測定資料と同じです。
