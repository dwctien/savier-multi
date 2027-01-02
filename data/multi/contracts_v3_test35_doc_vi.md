# Contract test35 và C008: bản tiếng Việt để đọc duyệt

Sinh bởi `scripts/export_contracts_vi.py`. Bản dịch rút gọn do LLM viết, chưa có người soát; judge dùng câu tiếng Anh trong file contract.

- Số trong ngoặc vuông là mức quan trọng: 3 cao nhất, 1 thấp nhất.
- **Phải có**: thiếu thì trừ điểm. **Tùy ảnh**: không tính vào điểm chính. **Dễ nhầm với**, **Lỗi rò rỉ**: thấy trong ảnh là lỗi.
- *(chưa có nguồn)*: trang đã trích không nói rõ điều này. *(theo sự kiện)*: thực thể là sự kiện, không tính vào điểm thực thể.

# Chỉ duyệt mục được đánh dấu (13 prompt)

Người duyệt mới xem các mục ghi ở dòng "Đã duyệt"; phần còn lại chưa có người đọc.

## C002

> Người phụ nữ mặc áo bà ba màu tím, quàng khăn rằn, đứng trên ghe gỗ chở đầy trái cây ở chợ nổi lúc sáng sớm.

- **Đã duyệt:** Người duyệt chốt 2027-01-02: cn_sample_poles conditional, kr_on_head_or_neck mức 1 (đã có trong bản nháp).
- **áo bà ba**. Phải có: hàng nút cài dọc giữa ngực áo [3]; cổ áo hở, không có cổ đứng [2]; áo dài qua hông, xẻ hai bên [2]. Tùy ảnh: quần dài ống rộng, trơn [2]. Dễ nhầm với: sườn xám Trung Quốc (áo liền thân bó, cổ đứng, xẻ tà, không có quần); áo Đường trang Trung Quốc (cổ đứng, khuy vải thắt nút); kebaya Indonesia/Mã Lai (áo ren hoặc thêu, mặc với váy quấn dài).
- **khăn rằn**. Phải có: ô vuông nhỏ hai màu đan nhau (đen-trắng, xanh-trắng, đỏ-trắng) [3]; khăn quấn trên đầu hoặc vắt quanh cổ [1]. Tùy ảnh: khăn dài, hẹp, hai đầu thả [2]. Dễ nhầm với: keffiyeh Trung Đông (khăn vuông lớn, giữ bằng vòng dây trên đầu); vải tartan Scotland (sọc nhiều màu, to nhỏ khác nhau).
- **chợ nổi**. Phải có: nhiều ghe thuyền tụ trên sông để buôn bán [3]; vài chiếc chở hàng bán, chủ yếu là trái cây, rau củ [3]. Tùy ảnh: hàng mẫu treo trên cây sào cao (cây bẹo) [2]. Dễ nhầm với: chợ nổi Thái (người bán áo xanh, nón rơm rộng vành, kênh hẹp hai bên là cửa hàng).
- **Quan hệ:** người mặc áo bà ba chính là người quàng khăn rằn [3]; người phụ nữ đứng trên ghe gỗ [3]; chiếc ghe cô đứng chở đầy trái cây [2].
- **Lỗi rò rỉ:** áo có hoa văn ô vuông giống khăn.
- **Bối cảnh:** áo màu tím [2]; ánh sáng sáng sớm [1].

## C004

> Người phụ nữ H'Mông mặc váy xòe thổ cẩm đứng trên con đường đá ngoằn ngoèo giữa cao nguyên đá Đồng Văn.

- **Đã duyệt:** Người duyệt chốt 2027-01-02: vx_pleated giữ required, nguồn là câu prompt; bỏ dv_sharp_peaks (đã có trong bản nháp).
- **váy xòe thổ cẩm H'Mông**. Phải có: váy xòe, nhiều nếp gấp nhỏ [3]; hoa văn hình học thêu, ghép vải hoặc vẽ sáp ong [3]; trang trí nhiều màu rực rỡ [2]. Dễ nhầm với: váy sinh Lào/Thái (váy ống thẳng, không xếp nếp); trang phục lễ hội Miêu ở Trung Quốc (mũ bạc lớn, trang sức bạc nặng).
- **cao nguyên đá Đồng Văn**. Phải có: đá vôi lộ ra khắp mặt đất và sườn núi [3]; núi dốc dựng quanh thung lũng sâu [3]. Dễ nhầm với: núi Quế Lâm (dọc con sông xanh rộng, lặng); rừng đá Thạch Lâm (cột đá cao, hẹp, đứng san sát).
- **Quan hệ:** người phụ nữ đứng trên con đường ngoằn ngoèo [3]; con đường uốn qua vùng núi đá [2].
- **Bối cảnh:** đường bằng đá hoặc xẻ qua đá [1].

## C008

> Các liền anh mặc áo the khăn xếp và các liền chị mặc áo tứ thân, đội nón quai thao hát quan họ đối đáp trên thuyền giữa hồ nước.

- **Đã duyệt:** Người duyệt chốt 2027-01-02: bỏ vế "đối mặt" (đối đáp là hát qua lại); áo tứ thân chỉ có hai tà trước buông rời, hai tà sau khâu liền (trang Áo tứ thân).
- **hát quan họ**. Phải có: nam và nữ cùng hát [3]. Tùy ảnh: vài người nữ cầm quạt hoặc nón khi hát [1]. Dễ nhầm với: kinh kịch Trung Quốc (vẽ mặt cách điệu, mũ tuồng cầu kỳ); geisha Nhật (kimono, obi, mặt trắng).
- **áo tứ thân**. Phải có: phía trước áo ngoài buông thành hai tà rời [3]; áo ngoài không cài nút, để hở phía trước [3]; thấy yếm màu và áo cánh sáng màu bên trong [3]; dải lưng màu buộc ngang eo, ngoài váy [2]. Dễ nhầm với: Hán phục (vạt trước chéo nhau); kimono Nhật (vạt quấn, đai obi rộng).
- **nón quai thao**. Phải có: nón tròn rất rộng, mặt phẳng, không nhọn [3]; vành nón có gờ thấp quanh mép [3]; quai hoặc tua lụa màu buông từ nón [3]. Dễ nhầm với: nón nhọn thay cho nón dẹt rộng.
- **áo the khăn xếp**. Phải có: nam mặc áo dài sẫm màu qua gối, có quần [3]; áo cổ đứng, cài bên [2]; nam đội khăn xếp thấp, sẫm màu, gấp gọn [3]. Dễ nhầm với: trường sam Trung Quốc với mũ chỏm tròn; khăn turban Nam Á cao, phồng.
- **Quan hệ:** người hát nam mặc áo dài sẫm màu [3]; người hát nam đội khăn xếp [3]; người hát nữ mặc áo tứ thân [3]; người hát nữ đội nón dẹt rộng [3].
- **Lỗi rò rỉ:** nam đội nón quai thao; nam mặc áo tứ thân với yếm; nữ mặc áo the khăn xếp như nam.
- **Bối cảnh:** người hát ở trên thuyền giữa hồ [2].

## C009

> Người thợ gói cốm xanh vào lá sen rồi buộc bằng sợi rơm nếp, bên cạnh là cối đá và chày gỗ giã cốm.

- **Đã duyệt:** Người duyệt đồng ý 2027-01-02: Lá đã gấp quanh cốm thường không thấy tâm lá, nên hạ từ 3 xuống 2.
- **cốm**. Phải có: thứ được gói là những hạt nhỏ, dẹt [3]; hạt màu xanh [3]. Dễ nhầm với: lo mai gai Trung Quốc (gói lá bọc nắm xôi với thịt); mochi Nhật (khối bột gạo trắng mịn).
- **gói lá sen**. Phải có: lá đang được gấp quanh cốm [3]; lá rộng, tròn, gân tỏa từ giữa [2]. Dễ nhầm với: zongzi Trung Quốc (gói nhọn hình tháp, lá hẹp); tamale Trung Mỹ (gói bằng vỏ ngô khô nhạt màu).
- **cối đá chày gỗ**. Phải có: cối bằng đá [3]; có chày gỗ đi cùng cối [3]. Tùy ảnh: chày là thanh dài, nặng [2]. Dễ nhầm với: molcajete Mexico (cối đá núi lửa nhỏ, ba chân ngắn); bộ usu và kine Nhật (vồ gỗ lớn giã bột trắng).
- **rơm nếp**. Phải có: gói lá buộc bằng sợi rơm lúa [3]; sợi buộc là thân cây khô, mảnh [2].
- **Quan hệ:** người thợ là người đang gói cốm vào lá [3]; cối và chày ở cạnh người thợ [2].
- **Lỗi rò rỉ:** chày bằng đá giống cối; cốm bọc bằng rơm thay vì lá.

## C011

> Một ban đờn ca tài tử đàn hát dưới tán vườn cây ăn trái ven kênh rạch miền Tây, trong đó một người ôm đàn kìm còn một người kéo đàn cò.

- **Đã duyệt:** Người duyệt đồng ý 2027-01-02: Guitar phím lõm và đàn tỳ bà là nhạc cụ thật của đờn ca tài tử, nên chỉ coi là nhầm khi chúng thay cho đàn kìm. Trang Đàn nhị tả cần đàn dáng thẳng đứng, cắm vào bát nhị.
- **đờn ca tài tử**. Phải có: ít nhất một người đang hát [3]; ít nhất hai loại đàn dây khác nhau [3]. Tùy ảnh: mặc đồ thường ngày, không phải đồ diễn [2]. Dễ nhầm với: gamelan Indonesia (ngồi sau dàn phím kim loại và cồng); gagaku Nhật (áo cung đình, thổi khèn).
- **đàn kìm**. Phải có: đàn gảy có thùng tròn dẹt như trăng rằm [3]; cần đàn dài, mảnh [3]. Tùy ảnh: đàn gảy có hai dây [2]. Dễ nhầm với: đàn tỳ bà (hình quả lê) thay cho đàn thùng tròn; guitar thùng thắt eo thay cho đàn thùng tròn.
- **đàn cò**. Phải có: đàn kéo có bầu nhỏ ở cuối cần thẳng, mảnh [3]; đàn kéo dựng đứng, không kẹp dưới cằm [3]. Tùy ảnh: đàn kéo có hai dây [2]. Dễ nhầm với: vĩ cầm phương Tây; đàn đầu ngựa Mông Cổ.
- **vườn cây trái miệt vườn**. Phải có: thấy trái trên cây [2]; kênh hoặc rạch nhỏ chạy cạnh vườn [3]. Dễ nhầm với: vườn cây ôn đới trồng thẳng hàng trên thảm cỏ xén.
- **Quan hệ:** đàn gảy và đàn kéo do hai người khác nhau chơi [3]; ban nhạc ngồi dưới tán cây [2].
- **Lỗi rò rỉ:** đàn thùng tròn lại kéo bằng vĩ; đàn kéo lại có thùng tròn to của đàn kìm.

## C014

> Nữ sinh mặc áo dài trắng dắt xe đạp dưới hàng cây phượng rợp bóng mát.

- **Đã duyệt:** Người duyệt chốt 2027-01-02: giữ hoa đỏ là required, mức 3.
- **áo dài**. Phải có: áo xẻ hai bên từ eo thành tà trước và tà sau [3]; mặc quần dài bên trong [3]; tà áo dài qua gối [2]. Tùy ảnh: thân trên ôm, tay dài [2]. Dễ nhầm với: sườn xám Trung Quốc (áo liền thân bó, cổ đứng, xẻ tà, không có quần); đồng phục thủy thủ Nhật.
- **xe đạp**. Phải có: xe hai bánh có bàn đạp [3]; bánh mảnh, có nan hoa [2]. Dễ nhầm với: xe máy tay ga.
- **hàng cây phượng**. Phải có: cây có nhiều hoa đỏ hoặc đỏ cam [3]; vài cây đứng thành hàng [2]. Tùy ảnh: tán rộng, xòe, rậm [2]. Dễ nhầm với: hoa anh đào (trắng hoặc hồng nhạt); phượng tím (hoa xanh tím).
- **Quan hệ:** cô gái dắt xe đạp, không đạp xe [3]; cô gái ở dưới hàng cây [2].
- **Lỗi rò rỉ:** áo dài màu đỏ hoặc có hoa đỏ như trên cây.
- **Bối cảnh:** áo dài màu trắng [2]; cây đổ bóng mát xuống đường [1].

## C015

> Trong lễ ăn hỏi, đoàn bưng tráp sơn đỏ đựng trầu cau và bánh phu thê nối nhau bước qua sân gạch.

- **Đã duyệt:** Người duyệt đồng ý 2027-01-02: Trang Lễ ăn hỏi: bánh đựng trong hộp giấy đỏ hoặc bọc giấy đỏ, nên câu rò rỉ "bánh đỏ bóng" phạt oan ảnh đúng.
- **lễ ăn hỏi** *(theo sự kiện)*. Phải có: nhiều người đi nối nhau thành hàng [3]. Tùy ảnh: người trong hàng mặc đồ lễ truyền thống [2]. Dễ nhầm với: đám cưới phương Tây (cô dâu váy trắng).
- **tráp sơn đỏ trầu cau**. Phải có: tráp màu đỏ, sơn bóng [3]; ít nhất một tráp có lá trầu và quả cau [3]; có vài tráp giống nhau [2]. Dễ nhầm với: giỏ quà phương Tây thắt nơ.
- **bánh phu thê**. Phải có: từng bánh nhỏ gói lá, giấy, màng, hoặc đựng hộp nhỏ [3]; bánh xếp trên một tráp [2]. Tùy ảnh: bánh bóc ra vàng trong, có sợi dừa [2]. Dễ nhầm với: bánh cưới nhiều tầng phủ kem trắng.
- **Quan hệ:** chính những người đi trong hàng bưng tráp [3]; đoàn người đi qua sân lát gạch [2].
- **Lỗi rò rỉ:** trầu cau gắn lên quần áo hoặc đầu người bưng.

## C026

> Một nghệ sĩ cải lương mặc phục trang lóng lánh và đội mão hoa đang biểu diễn trên sân khấu dưới ánh đèn màu.

- **Đã duyệt:** Người duyệt chốt 2027-01-02: giữ mh_built, chưa có nguồn.
- **cải lương**. Phải có: nghệ sĩ ở trên sân khấu [3]; đang hát hoặc diễn một vai [3]. Tùy ảnh: có phông vẽ hoặc trang trí sân khấu phía sau [2]. Dễ nhầm với: kinh kịch (cả mặt vẽ hoa văn đậm).
- **phục trang cải lương**. Phải có: trang phục lấp lánh kim sa, hạt cườm hoặc chỉ kim loại [3]. Tùy ảnh: áo dài kiểu cung đình hoặc truyện cổ [2]. Dễ nhầm với: đồ showgirl phương Tây (hở, gắn lông vũ).
- **mão hoa cải lương**. Phải có: mão trang trí bằng hoa [3]; mão dựng cầu kỳ, không phải vài bông hoa cài tóc *(chưa có nguồn)* [2]. Dễ nhầm với: mặt nạ khon Thái che kín mặt.
- **Quan hệ:** cùng một người mặc đồ lóng lánh và đội mão hoa [3].
- **Lỗi rò rỉ:** hoa lớn phủ sân khấu thay vì ở trên mão.
- **Bối cảnh:** đèn màu chiếu lên sân khấu [2].

## C030

> Cầu Long Biên với dàn thép rỉ sét bắc qua sông Hồng lúc hoàng hôn.

- **Đã duyệt:** Người duyệt đồng ý 2027-01-02: Nước sông Hồng đỏ rõ nhất vào mùa lũ; ngoài mùa lũ là nâu đục.
- **cầu Long Biên**. Phải có: cầu bằng dàn thép [3]; cầu dài, thấp, nhiều nhịp đặt trên hàng trụ [3]; thép rỉ sét, cũ [2]. Tùy ảnh: đường ray ở giữa, hai bên là làn xe [2]. Dễ nhầm với: cầu treo kiểu Cổng Vàng; cầu vòm đá.
- **sông Hồng**. Phải có: nước đục, màu nâu hoặc nâu đỏ [3]; sông rộng [2].
- **Quan hệ:** cầu bắc qua sông [3].
- **Bối cảnh:** lúc hoàng hôn [2].

## C037

> Đám trẻ con cầm đèn ông sao rước đèn trong sân khu phố dưới ánh trăng rằm vào đêm Tết Trung Thu.

- **Đã duyệt:** Người duyệt đồng ý 2027-01-02: Bỏ vế "giống đèn lồng" vì trăng tròn bình thường cũng dễ bị chấm YES.
- **đèn ông sao**. Phải có: đèn hình ngôi sao năm cánh [3]; mỗi đèn có cán cầm [2]. Tùy ảnh: đèn đang sáng [2]; dán giấy hoặc màng màu rực rỡ [2]. Dễ nhầm với: đèn sao parol Giáng sinh Philippines treo ở nhà hoặc trên cây; trẻ em chỉ cầm đèn lồng tròn.
- **Tết Trung Thu** *(theo sự kiện)*. Phải có: trăng tròn trên trời [3]; một nhóm trẻ đi rước cùng nhau [3]. Dễ nhầm với: Halloween (đèn bí ngô); tsukimi Nhật (bánh trắng bày với cỏ lau).
- **Quan hệ:** trẻ em là người cầm đèn ông sao [3]; đoàn rước đi qua sân giữa các nhà [2].
- **Lỗi rò rỉ:** mặt trăng có hình ngôi sao.
- **Bối cảnh:** ban đêm [2].

## C046

> Người phụ nữ Tày mặc áo chàm ngồi hát then, tay gảy cây đàn tính, phía sau là vách gỗ của ngôi nhà sàn.

- **Đã duyệt:** Người duyệt đồng ý 2027-01-02: Đàn tính cũng có bầu tròn, mô tả cũ khớp luôn với đàn đúng.
- **hát then**. Phải có: người phụ nữ đang hát [3]; vừa hát vừa đàn [3]. Tùy ảnh: ngồi khi hát [1].
- **đàn tính**. Phải có: bầu đàn tròn làm từ nửa quả bầu khô [3]; cần dài, mảnh, không có phím [3]; gảy bằng ngón tay, không kéo vĩ [2]. Tùy ảnh: hai hoặc ba dây [2]. Dễ nhầm với: banjo Mỹ (mặt tròn căng bằng vành và móc kim loại); đàn tam Trung Quốc (bầu nhỏ bọc da rắn).
- **áo chàm người Tày**. Phải có: áo màu chàm sẫm hoặc xanh đen [3]; áo trơn, không thêu, không hoa văn [3]. Dễ nhầm với: trang phục H'Mông thêu kín hoa văn nhiều màu; yukata Nhật (vạt quấn, đai rộng).
- **nhà sàn**. Phải có: vách sau lưng bằng ván gỗ [3]. Tùy ảnh: nhà dựng trên cột, sàn cao khỏi mặt đất [2]. Dễ nhầm với: nhà gỗ phương Tây, vách bằng thân gỗ tròn xếp chồng.
- **Quan hệ:** người mặc áo chàm là người gảy đàn [3]; người phụ nữ ngồi trước vách gỗ [2].
- **Lỗi rò rỉ:** bầu đàn màu chàm sẫm như áo.

## C048

> Đôi bàn tay đang cuốn gỏi cuốn trên tấm bánh tráng ẩm, bên cạnh là đĩa gỏi cuốn đã cuốn xong cùng chén tương đen đậu phộng.

- **Đã duyệt:** Người duyệt chốt 2027-01-02, theo cùng nguyên tắc như hạt mè ở C017: đậu phộng có thể đã xay lẫn trong tương.
- **gỏi cuốn**. Phải có: vỏ cuốn mềm, trong, không chiên [3]; thấy tôm, bún hoặc rau qua lớp vỏ [3]. Dễ nhầm với: chả giò chiên vàng; sushi cuộn rong biển Nhật.
- **bánh tráng**. Phải có: tấm bánh rất mỏng [3]; tấm bánh ẩm, mềm, nhìn xuyên được [3]. Dễ nhầm với: tortilla Mexico (đục, nướng chảo); lá rong biển sẫm màu.
- **tương đen đậu phộng**. Phải có: nước chấm trong chén màu nâu sẫm [3]. Tùy ảnh: có đậu phộng giã trong hoặc trên tương [3]; tương sánh đặc [2]. Dễ nhầm với: nước mắm ớt loãng, trong.
- **Quan hệ:** đôi tay đang cuốn nhân trong bánh tráng [3]; đĩa gỏi cuốn đã xong ở cạnh đôi tay [2]; chén tương ở cạnh đôi tay hoặc đĩa [2].
- **Lỗi rò rỉ:** cuốn đã xong bị phủ tương đen.

## C050

> Mâm cỗ Trung Thu với chiếc bánh nướng màu cánh gián in hoa văn, bánh được cắt đôi lộ nhân thập cẩm ôm lòng đỏ trứng muối.

- **Đã duyệt:** Người duyệt đồng ý 2027-01-02: Bánh dẻo vỏ trắng, không nướng, là bánh Trung thu truyền thống của Việt Nam và thường bày cùng bánh nướng.
- **mâm cỗ Trung Thu**. Phải có: đồ ăn bày trên một mâm [1]; có trái cây bày cùng bánh [2]. Tùy ảnh: có quả bưởi [2]. Dễ nhầm với: bánh dango Nhật trắng bày với cỏ lau.
- **bánh nướng**. Phải có: vỏ bánh nướng vàng nâu [3]; mặt bánh in hoa văn nổi [3]; lòng đỏ trứng tròn, cam hoặc vàng, ở giữa bánh cắt [3]. Tùy ảnh: nhân quanh lòng đỏ lổn nhổn các loại hạt, mứt [2]. Dễ nhầm với: bánh nướng nhân thịt heo đông của Anh.
- **Quan hệ:** bánh ở trên mâm [2]; một chiếc bánh cắt đôi, thấy nhân [3].
- **Lỗi rò rỉ:** trái cây bị in hoa văn của bánh; lòng đỏ nằm ngoài bánh, trên mâm.

# Chưa có người đọc (16 prompt)

Toàn bộ là bản nháp của LLM.

## C003

> Trong buổi diễn múa rối nước ban ngày, các con rối gỗ chao trên mặt nước trước thủy đình mái ngói, còn người xem ngồi quanh hồ.

- **múa rối nước**. Phải có: con rối diễn ngay trên mặt nước [3]; không thấy người điều khiển rối [2]. Tùy ảnh: sân khấu có cờ, quạt hoặc lọng [1]. Dễ nhầm với: bunraku Nhật (người áo đen điều khiển rối lớn lộ rõ, sân khấu khô).
- **rối gỗ**. Phải có: con rối là khối gỗ tạc [3]; con rối sơn nhiều màu [2]. Tùy ảnh: con rối là dân làng lao động hoặc rồng, lân [2]. Dễ nhầm với: rối dây phương Tây, treo và giật dây từ trên.
- **thủy đình**. Phải có: thủy đình có mái đứng trong ao, sau các con rối [3]; mái ngói, góc mái cong lên [2]; có màn hoặc mành che mặt trước, hướng về con rối [2]. Dễ nhầm với: đình hóng mát Trung Quốc (lục giác hoặc bát giác, để trống, không có mành); tháp nhiều tầng mái.
- **Quan hệ:** con rối ở trên mặt nước, trước thủy đình [3]; khán giả ngồi quanh ao [2].
- **Lỗi rò rỉ:** người thật mặc trang phục diễn dưới nước thay cho con rối; con rối ngồi lẫn trong khán giả.
- **Bối cảnh:** diễn vào ban ngày [2].

## C007

> Vào mùa gặt trên ruộng bậc thang Mù Cang Chải, người dân cắt lúa chín bằng liềm và xếp các bó lúa trên bờ ruộng.

- **ruộng bậc thang Mù Cang Chải**. Phải có: ruộng lúa xếp nhiều bậc lên sườn núi [3]; bờ ruộng uốn cong theo sườn đồi [2]. Tùy ảnh: có chỗ ruộng vòng quanh quả đồi tròn (dáng mâm xôi) [2]. Dễ nhầm với: ruộng bậc thang Ifugao, Philippines (bờ kè đá cao); ruộng bậc thang Bali (có đền thờ nước giữa ruộng).
- **liềm gặt lúa**. Phải có: dụng cụ cắt có lưỡi cong [3]; dụng cụ nhỏ, cầm một tay [3]. Dễ nhầm với: lưỡi hái phương Tây cán dài, vung hai tay.
- **bó lúa**. Phải có: lúa cắt được bó thành từng bó riêng [3]; bông lúa còn trên thân, quay cùng một phía trong mỗi bó [2]. Dễ nhầm với: cuộn rơm tròn lớn do máy cuộn; bó lúa mì dựng đứng, tựa vào nhau trên đồng bằng phẳng.
- **Quan hệ:** người dân đang cắt lúa bằng dụng cụ lưỡi cong [3]; họ làm việc trên ruộng bậc thang [2]; các bó lúa xếp dọc bờ ruộng [3].
- **Bối cảnh:** lúa chín vàng [2].

## C016

> Trong đêm hát bội ở đình làng, các diễn viên vẽ mặt, đội mũ kép và mang râu dài múa trên sân khấu, bên cạnh là chiếc trống chầu.

- **hát bội**. Phải có: diễn viên đội mũ tuồng lớn [3]; ít nhất một diễn viên mang râu dài [3]; trang phục thêu nhiều màu [2]. Dễ nhầm với: kịch Noh Nhật (đeo mặt nạ gỗ); kabuki Nhật (lối đi dài xuyên qua khán giả).
- **vẽ mặt tuồng**. Phải có: mặt phủ lớp hóa trang dày [3]; màu vẽ mạnh: đỏ, trắng, đen hoặc xanh [3]. Dễ nhầm với: mặt trắng toàn bộ kiểu geisha, không có nét vẽ khác.
- **đình làng**. Phải có: mái ngói lớn, góc mái cong lên [3]; cột gỗ tròn to đỡ mái [2]. Tùy ảnh: hai con rồng trên nóc mái [1]. Dễ nhầm với: đền Thần đạo Nhật có cổng torii; tháp nhiều tầng mái.
- **trống chầu**. Phải có: trống gỗ lớn hình thùng [3]. Tùy ảnh: đánh trống bằng dùi [2]. Dễ nhầm với: dàn trống phương Tây có chũm chọe.
- **Quan hệ:** diễn viên vẽ mặt cũng là người đội mũ [3]; diễn viên diễn trên sân khấu [2]; trống đặt bên cạnh sân khấu [2].
- **Lỗi rò rỉ:** khán giả hoặc người đánh trống cũng vẽ mặt; mặt tuồng vẽ trên trống.
- **Bối cảnh:** diễn vào ban đêm [2].

## C018

> Một người phụ nữ dân tộc H'Mông mặc trang phục truyền thống đang hái chè trên đồi chè xanh mướt, sọt tre đầy búp chè sau lưng.

- **đồi chè**. Phải có: đất phủ bụi cây xanh thấp, dày, được xén [3]; bụi cây trải trên đồi hoặc sườn dốc [3]. Dễ nhầm với: vườn nho leo giàn; ruộng bậc thang ngập nước.
- **hái chè**. Phải có: tay người phụ nữ đang hái lá [3]. Tùy ảnh: hái búp non ở ngọn [2]. Dễ nhầm với: cắt cây bằng liềm.
- **sọt tre**. Phải có: sọt đan bằng nan tre [3]; sọt đầy lá chè xanh [3]. Tùy ảnh: sọt cao, gần hình trụ [2]. Dễ nhầm với: ba lô vải.
- **trang phục truyền thống H'Mông**. Phải có: hoa văn hình học thêu, ghép vải hoặc vẽ sáp ong [3]; có dải màu rực rỡ nổi bật [2]. Tùy ảnh: váy xòe nhiều nếp gấp nhỏ *(chưa có nguồn)* [2]. Dễ nhầm với: váy sinh Lào/Thái (váy ống thẳng); trang phục lễ hội Miêu ở Trung Quốc (mũ bạc lớn).
- **Quan hệ:** người mặc trang phục hoa văn là người hái chè [3]; sọt đeo sau lưng người phụ nữ [3].
- **Lỗi rò rỉ:** sọt phủ hoa văn thêu giống quần áo.

## C020

> Nồi bánh tét gói lá chuối luộc trên bếp củi, bên cạnh là một đòn bánh đã cắt khoanh lộ nhân đậu xanh và thịt mỡ.

- **bánh tét**. Phải có: bánh hình trụ dài, to [3]; gói lá chuối xanh [3]; bánh cắt thành khoanh tròn dày [3]. Tùy ảnh: có dây buộc quanh bánh [2]. Dễ nhầm với: bánh chưng vuông thay cho bánh hình trụ; zongzi Trung Quốc (hình tháp hoặc nón).
- **nhân đậu xanh thịt mỡ**. Phải có: thấy lớp đậu xanh vàng trong khoanh bánh [3]; thấy miếng thịt heo có mỡ [3]; nhân ở giữa, nếp bao quanh [2]. Dễ nhầm với: sushi cuộn rong biển Nhật.
- **Quan hệ:** bánh nguyên đòn đang luộc trong nồi [3]; nồi đặt trên bếp củi [3]; bánh đã cắt ở cạnh nồi [2].
- **Lỗi rò rỉ:** đậu xanh hoặc thịt phủ ngoài đòn bánh; khoanh bánh đã bóc lại nằm trong nồi luộc.

## C022

> Một người đàn ông người Gia Rai mặc trang phục thổ cẩm truyền thống đang chơi đàn t'rưng bên bờ suối.

- **đàn t'rưng**. Phải có: bộ phận phát âm là ống tre [3]; ống tre dài ngắn tăng dần, xếp cạnh nhau [3]; người đàn ông dùng dùi gõ [2]. Tùy ảnh: dãy ống treo trên giá [1]. Dễ nhầm với: xylophone phương Tây (thanh gỗ dẹt); angklung Indonesia (khung nhỏ cầm tay, lắc).
- **trang phục thổ cẩm Gia Rai**. Phải có: đồ truyền thống bằng vải chàm sẫm hoặc đen [3]; dải dệt đỏ trắng chạy dọc mép vải [3]. Tùy ảnh: đóng khố có tua ở đầu [2]; quấn khăn sẫm màu trên đầu [2]. Dễ nhầm với: mũ lông chim của người da đỏ Bắc Mỹ.
- **Quan hệ:** người mặc đồ truyền thống là người chơi đàn [3]; người và đàn ở bên bờ suối [3].
- **Lỗi rò rỉ:** ống tre phủ hoa văn thổ cẩm của quần áo.

## C024

> Người thợ chuốt bình gốm trên bàn xoay, phía sau là chiếc lò bầu gạch cổ nhiều tầng.

- **làm gốm**. Phải có: người thợ làm trên bàn xoay nằm ngang [3]; hai tay đang nặn đất ướt [3]; bình đang làm là đất mộc, chưa tráng men [2]. Dễ nhầm với: vẽ trang trí lên bình đã xong.
- **lò bầu gạch cổ**. Phải có: lò xây bằng gạch cũ [3]; lò có nhiều bầu hình vòm nối thành dãy [3]. Tùy ảnh: lò dốc dần, bầu sau cao hơn bầu trước [2]. Dễ nhầm với: lò hình chai của Anh, đứng một mình.
- **Quan hệ:** bình đang làm đặt trên bàn xoay [3]; lò ở phía sau người thợ [2].
- **Lỗi rò rỉ:** bình có vân gạch của lò.

## C027

> Ở sân phơi hương của làng nghề, hàng trăm bó chân hương xòe tròn xếp kín sân gạch, còn người thợ ngồi bó thêm một bó mới.

- **làng hương**. Phải có: sân lát gạch [2]; hàng chục, hàng trăm bó phủ kín sân [3]; các bó phơi ngoài trời [2]. Dễ nhầm với: nhang đang cháy, bốc khói trong lư.
- **bó chân hương**. Phải có: mỗi bó gồm nhiều que dài, mảnh [3]; các bó xòe tròn như bông hoa [3]. Tùy ảnh: que nhuộm đỏ hoặc hồng *(chưa có nguồn)* [2]. Dễ nhầm với: nhang vòng Trung Quốc; đũa ngắn.
- **Quan hệ:** người thợ đang bó một bó que [3]; người thợ ngồi giữa các bó trong sân [2].
- **Lỗi rò rỉ:** nón hoặc quần áo người thợ làm bằng que hương.

## C029

> Một nam nghệ sĩ mặc áo dài, đầu đội khăn xếp, đang chơi đàn bầu.

- **áo dài nam**. Phải có: áo dài tới gối hoặc dài hơn [3]; cổ đứng, cài bên [2]. Tùy ảnh: mặc quần dài bên trong [2]. Dễ nhầm với: trường sam Trung Quốc với mũ chỏm tròn; kimono Nhật (vạt quấn, đai obi rộng).
- **khăn xếp**. Phải có: khăn là vành vải thấp quanh đầu [3]; vải xếp thành nhiều nếp đều, so le [2]. Dễ nhầm với: khăn turban Nam Á cao, phồng.
- **đàn bầu**. Phải có: đàn có đúng một dây [3]; thân đàn là hộp hoặc ống dài, hẹp, đặt nằm [3]; cần mảnh, dẻo dựng đứng ở một đầu [3]. Tùy ảnh: gảy dây bằng que nhỏ [2]. Dễ nhầm với: đàn tranh Trung Quốc (khoảng hai mươi dây); đàn nhị hồ Trung Quốc (hai dây, kéo vĩ).
- **Quan hệ:** người mặc áo dài là người chơi đàn [3]; người mặc áo dài là người đội khăn [2].

## C032

> Người phụ nữ đội nón lá, quang gánh hàng rong trên vai, đi bộ dọc con phố cổ Hà Nội lúc sáng sớm.

- **nón lá**. Phải có: nón hình chóp nhọn [3]; nón bằng lá nhạt màu trên khung mảnh [2]. Tùy ảnh: có quai dưới cằm [1]. Dễ nhầm với: nón quai thao (dẹt, rộng) thay cho nón nhọn; mũ rơm phương Tây.
- **gánh hàng rong**. Phải có: hàng treo ở đòn gánh đặt trên một vai [3]; mỗi đầu đòn treo một thúng hoặc quang [3]; trong thúng có hàng bán: trái cây, hoa hoặc đồ ăn [2]. Dễ nhầm với: ách gánh sữa phương Tây đặt ngang hai vai; hàng chở bằng xe đẩy.
- **Quan hệ:** người đội nón là người gánh hàng [3]; đi dọc phố có nhà cũ, thấp, hẹp [2].
- **Lỗi rò rỉ:** nón treo trên đòn gánh hoặc nằm trong thúng, không ở trên đầu.
- **Bối cảnh:** ánh sáng sáng sớm [1].

## C034

> Một ổ bánh mì kẹp đầy thịt, đồ chua và rau mùi được bày trên xe đẩy bán hàng ven đường.

- **bánh mì**. Phải có: ổ bánh ngắn, vỏ mỏng giòn, xẻ dọc [3]; có lát hoặc miếng thịt heo [2]; thấy đồ chua bào sợi và rau mùi [3]. Dễ nhầm với: bánh mì sub Mỹ (ổ mềm dài, phô mai, thịt nguội); hamburger.
- **xe đẩy bán hàng rong**. Phải có: xe có bánh [3]; xe nhỏ, một người đẩy được [2]. Tùy ảnh: trên xe bày đồ ăn hoặc nguyên liệu [2]. Dễ nhầm với: xe tải bán đồ ăn kiểu Mỹ.
- **Quan hệ:** ổ bánh mì ở trên xe [3]; xe đứng ven đường [2].

## C035

> Phố cổ Hội An về đêm với những chiếc đèn lồng lụa nhiều màu treo dọc theo các bức tường vàng, du khách tấp nập dạo phố.

- **đèn lồng lụa Hội An**. Phải có: đèn lồng bọc lụa hoặc vải mịn [3]; đèn nhiều màu khác nhau [3]. Tùy ảnh: đèn nhiều dáng: tròn, bầu dục, quả trám *(chưa có nguồn)* [1]. Dễ nhầm với: đèn trời đang bay; đèn giấy Nhật có chữ Nhật.
- **phố cổ Hội An**. Phải có: tường nhà màu vàng đất [3]; nhà cũ chỉ một, hai tầng [3]; phố hẹp [2]. Tùy ảnh: mái dốc lợp ngói âm dương [2]. Dễ nhầm với: phố Gion Nhật (nhà gỗ sẫm màu); phố hiện đại nhà cao tầng.
- **Quan hệ:** đèn treo dọc tường nhà [3]; nhiều người đi bộ trên phố [2].
- **Lỗi rò rỉ:** tường nhà sơn nhiều màu sặc sỡ như đèn.
- **Bối cảnh:** ban đêm [2].

## C036

> Một nhóm người Tây Nguyên đánh cồng chiêng xếp thành vòng tròn quanh đống lửa, phía sau là ngôi nhà rông mái cao.

- **cồng chiêng Tây Nguyên**. Phải có: nhạc cụ là cồng chiêng đồng, tròn [3]; vài người, mỗi người đánh một chiếc [3]; đánh bằng dùi hoặc bằng tay [2]. Dễ nhầm với: gamelan Indonesia (ngồi sau dàn phím kim loại và cồng); một chiếc cồng lớn treo trên giá cố định.
- **nhà rông Tây Nguyên**. Phải có: mái rất cao, dốc, cao hơn vách nhiều [3]; nhà dựng trên cột gỗ, sàn cao [2]; mái lợp tranh [2]. Dễ nhầm với: nhà tongkonan Toraja (mái hình thuyền); nhà rumah gadang Minangkabau (mái cong nhiều sừng).
- **Quan hệ:** người diễn đứng thành vòng quanh đống lửa lớn [3]; nhà mái cao ở phía sau họ [2].
- **Lỗi rò rỉ:** cồng chiêng gắn lên nhà thay vì người cầm.

## C040

> Cô dâu mặc áo dài đỏ và chú rể mặc áo the đứng cạnh nhau trong lễ ăn hỏi truyền thống, phía trước là mâm quả phủ khăn đỏ.

- **áo dài cô dâu chú rể**. Phải có: cô dâu mặc áo dài xẻ hai bên, có quần dài [3]; áo cô dâu màu đỏ [2]; chú rể mặc áo dài truyền thống tới gối hoặc dài hơn [3]. Tùy ảnh: cô dâu hoặc chú rể đội khăn vành tròn [2]. Dễ nhầm với: hanbok Hàn Quốc; áo cưới Thần đạo Nhật (kimono trắng); trường sam Trung Quốc với mũ chỏm tròn.
- **mâm quả phủ khăn đỏ**. Phải có: mâm phủ khăn đỏ [3]; có vài mâm phủ khăn giống nhau [2]. Tùy ảnh: mâm hoặc hộp hình tròn [2]. Dễ nhầm với: giỏ quà phương Tây thắt nơ.
- **lễ ăn hỏi** *(theo sự kiện)*. Phải có: hai người đứng cạnh nhau, đều mặc lễ phục [1]. Tùy ảnh: trong phòng có bàn thờ hoặc trang trí đỏ [2]. Dễ nhầm với: đám cưới phương Tây (cô dâu váy trắng).
- **Quan hệ:** cô dâu và chú rể đứng cạnh nhau [1]; mâm phủ khăn ở trước mặt hai người [3].
- **Lỗi rò rỉ:** khăn đỏ như khăn phủ mâm trùm lên đầu hoặc mặt cô dâu; chú rể mặc áo đỏ thay cho cô dâu.

## C045

> Ông bà ngồi trên bộ ghế gỗ, tươi cười trao phong bao lì xì đỏ cho cháu nhỏ khoanh tay chúc Tết.

- **bao lì xì đỏ**. Phải có: vật đang trao là phong bao đỏ [3]; phong bao nhỏ, bằng giấy [2]. Tùy ảnh: có in hoa văn vàng [1]. Dễ nhầm với: đưa tiền mặt, không có bao.
- **chúc Tết**. Phải có: trẻ khoanh tay trước ngực [3]; trẻ hơi cúi người [2]. Tùy ảnh: người lớn mỉm cười [1]. Dễ nhầm với: sebae Hàn Quốc (trẻ mặc hanbok lạy sát đất).
- **Tết Nguyên Đán** *(theo sự kiện)*. Phải có: có hoa hoặc trái cây trang trí [2]. Tùy ảnh: có câu đối đỏ hoặc trang trí đỏ [1]. Dễ nhầm với: kadomatsu Nhật (ống tre vát và cành thông); cây thông Giáng sinh.
- **Quan hệ:** ông bà là người trao bao lì xì cho trẻ [3]; ông bà ngồi trên ghế gỗ dài [2].
- **Lỗi rò rỉ:** trẻ đưa bao lì xì cho người lớn; người lớn khoanh tay cúi chào thay cho trẻ.
- **Bối cảnh:** hai người lớn là một ông và một bà lớn tuổi [2].

## C047

> Người phụ nữ dân tộc Thái đội khăn piêu ngồi dệt thổ cẩm trên khung cửi gỗ, tấm vải trên khung nổi hoa văn hình học nhiều màu.

- **dệt thổ cẩm**. Phải có: tấm vải đang dệt có hoa văn hình học [3]; hoa văn nhiều màu [2]. Tùy ảnh: hoa văn hơi nổi lên như thêu [2]. Dễ nhầm với: thảm Ba Tư dày, thắt nút.
- **khung cửi gỗ**. Phải có: khung cửi bằng gỗ [3]; nhiều sợi song song căng trên khung [3]. Tùy ảnh: có bàn đạp chân [2]. Dễ nhầm với: máy dệt công nghiệp bằng kim loại.
- **khăn piêu**. Phải có: khăn vải phủ hoặc quấn trên đầu [1]; khăn thêu nhiều màu [3]. Tùy ảnh: nền khăn đen hoặc chàm sẫm *(chưa có nguồn)* [2]. Dễ nhầm với: hijab che kín tóc và cổ.
- **Quan hệ:** người đội khăn thêu là người đang dệt [3]; tấm vải hoa văn ở trên khung cửi [2]; người phụ nữ ngồi ở khung cửi [2].
- **Lỗi rò rỉ:** khăn trên đầu chính là tấm vải còn trên khung.
