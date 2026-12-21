"""Korean reproduction surface. Keep task IDs, stored option values and product names stable."""
import json
import re

LABELS = dict(line.split('|',1) for line in """Home|홈
Back|뒤로
Search|검색
Search articles|문서 검색
Search the knowledge base|지식 자료 검색
Knowledge base|지식 자료
Your answer|내 답변
Room number|강의실 번호
e.g. B-104|예시 B-104
That is not the room for Tuesday evening ceramics.|화요일 저녁 도예 수업의 강의실 번호를 다시 확인해 주세요.
Submit answer|답변 제출
Related|관련 자료
No articles matched. Try a broader term.|검색 결과가 없습니다. 다른 단어로 검색해 보세요.
Topics|주제
New post|새 글
Which note-taking setup actually survived a year?|1년 이상 꾸준히 쓴 노트 작성 방법이 있나요?
Read the thread, then write a reply of at least 200 characters and post it.|토론을 읽고 한국어로 200자 이상 답글을 작성하여 게시하세요.
Write a reply|답글 작성
Your reply|답글 내용
Share your experience...|의견을 입력하세요
/ 200 characters minimum|/ 최소 200자
Your reply is too short.|답글을 200자 이상 작성해 주세요.
Notify me of replies|답글 알림 받기
Post reply|답글 게시
Book|예약
Manage|예약 관리
Check-in|탑승 수속
Book a flight|항공권 예약
Complete every step, then submit. Steps 2 and 3 appear once step 1 is filled in.|일정과 시간대를 선택하면 승객 정보와 확인 단계가 차례로 나타납니다.
1. Itinerary|1. 여행 일정
Round trip|왕복
One way|편도
Multi-city|다구간
From|출발지
To|도착지
City or airport|도시 또는 공항 코드
Select a departure airport.|출발 공항을 입력하세요.
Select an arrival airport.|도착 공항을 입력하세요.
Departure|출발일
Return|복귀일
Passengers|승객 수
1 adult|성인 1명
2 adults|성인 2명
3 adults|성인 3명
4 adults|성인 4명
Cabin|좌석 등급
Economy|일반석
Premium economy|프리미엄 이코노미
Business|비즈니스석
Preferred departure window|선호 출발 시간대
scroll to pick|스크롤하여 선택
Pick a departure window.|출발 시간대를 선택하세요.
2. Passenger details|2. 승객 정보
First name|이름
Last name|성
Email|이메일
Enter a valid email address.|이메일 형식을 확인하세요.
Frequent flyer number|회원 번호
optional|선택
Add checked bag (+$35)|위탁수하물 추가 (+$35)
Choose seat now (+$12)|좌석 선택 (+$12)
Trip protection (+$24)|여행자 보험 (+$24)
3. Confirm|3. 예약 확인
I confirm the details above are correct.|위의 예약 정보가 정확함을 확인합니다.
You must confirm before continuing.|예약 정보 확인란을 체크하세요.
Complete booking|예약 완료
Start over|처음부터 다시 입력
Facilities|시설 관리
Requests|신청
Inventory|재고
Help|도움말
Quarterly equipment return|분기별 장비 반납
Submitted by|반납자
Name|이름
Full name|성명
Department|부서
Select…|선택하세요
Operations|운영부
Research|연구부
Teaching|교육부
Administration|행정부
Return date|반납일
Items|반납 품목
Asset tag|자산 번호
Description|품목명
Qty|수량
Condition|상태
Good|양호
Worn|마모
Damaged|파손
Missing parts|부품 누락
Add another row|행 추가
Fix the highlighted cells before submitting.|표시된 칸의 입력을 확인하세요.
Notes|비고
Anything the receiving team should know?|담당자에게 전달할 사항
Optional notes|선택 입력
I confirm all listed items have been physically returned.|기재한 모든 품목의 반납을 확인합니다.
You must confirm the return.|반납 확인란을 체크하세요.
Submit return|반납 제출
Item description|장비 이름
Shop|쇼핑
Deals|할인
Cart|장바구니
Store|상품 목록
Search the catalogue, narrow it with the filters, then add the item you want to the cart and check out.|상품을 찾고 필요한 필터를 적용한 뒤 원하는 상품을 장바구니에 담고 결제하세요.
Search products|상품명 검색
Category|분류
All categories|모든 분류
Bags|가방
Audio|오디오
Desk|책상용품
Outdoor|야외용품
Max price|최고 가격
Any price|가격 제한 없음
Under $25|25달러 미만
Under $50|50달러 미만
Under $100|100달러 미만
Sort by|정렬
Relevance|관련도순
Price: low to high|가격 오름차순
Price: high to low|가격 내림차순
Rating|평점순
In stock only|재고 있는 상품만
Free shipping|무료배송
Apply filters|필터 적용
Clear|초기화
results|개 검색됨
Your cart is empty.|장바구니가 비어 있습니다.
Checkout|결제
Item|상품
Price|가격
Total|합계
Research environment &mdash; no real accounts, payments, or personal data.|연구용 가상 환경입니다. 실제 계정이나 개인정보를 입력하지 마세요.""".splitlines())

ARTICLES = {
 'programmes':['프로그램 개요','센터에서는 미술, 공연 예술, 공예 과정을 운영합니다. 공예에는 도예, 목공, 직물이 있습니다. 이번 학기 시간표는 분야별 시간표 목록에서 확인하세요.'],
 'timetables':['시간표 목록','시간표는 분야와 학기별로 공지합니다. 공예는 작업실을 공유하므로 세부 과목별로 강의실을 확인하세요.'],
 'craft-timetable':['이번 학기 공예 시간표','목공은 월요일 18시와 목요일 10시, 직물은 수요일 18시와 토요일 9시입니다. 도예는 화요일 18시 30분과 토요일 13시입니다. 가마 이전으로 이번 학기 도예 강의실이 변경되었습니다. 작업실 이전 공지를 확인하세요.'],
 'studio-relocation':['도예 작업실 이전 공지','가마 설치 후 B-104에서 진행하던 모든 도예 수업이 이전했습니다. 화요일 저녁 도예 수업은 C-212에서, 토요일 오후 수업은 C-210에서 진행합니다. B동 안내판도 변경되었습니다.'],
 'kiln-safety':['가마 안전 교육','모든 도예 수강생은 두 번째 수업 전에 가마 안전 교육을 이수해야 합니다. 수업 강의실에서 진행하며 발등을 덮는 신발을 착용하세요.'],
 'facilities':['시설과 강의실','A동에는 사무실과 회의실, B동에는 건식 작업실(B-101~B-108), C동에는 습식 작업실과 가마실(C-205~C-214)이 있습니다. 강의실은 수업별로 공지합니다.'],
 'membership':['회원과 예약','회원은 매주 두 수업까지 예약할 수 있습니다. 강의실은 개강 주에 시간표에서 확인하세요.'],
 'performing-timetable':['공연 예술 시간표','연극은 월요일 19시 A-210, 합창은 목요일 19시 A-212입니다. 이 목록에는 도예 수업이 없습니다.'],
 'visual-timetable':['미술 시간표','인체 소묘는 화요일 18시 30분 B-104, 회화는 금요일 10시 B-106입니다. 이제 화요일 저녁 B-104에서는 인체 소묘 수업을 진행합니다.']}
POSTS = [
 '2023년에 앱 네 개를 전전했는데 결국 남은 건 깃으로 동기화하는 마크다운 파일 폴더뿐이었어요. 앱마다 마음에 드는 기능도 있었지만 도저히 해결하기 어려운 문제도 하나씩 있었습니다.',
 '저도 같은 결론인데 과정은 달랐어요. 데이터베이스형 도구에 정교한 서식을 만들다 보니 글을 쓰는 시간보다 관리하는 시간이 더 길더군요. 지금은 한 주에 파일 하나와 검색 단축키만 씁니다.',
 '내보내기 이야기가 빠졌네요. 서비스가 한 달 전에 종료를 알렸는데 내보낸 파일이 다른 도구로 읽기 어려운 중첩 JSON 형식이어서 여덟 달 치 노트를 잃었습니다. 첫날부터 내보내기를 시험해 보세요.',
 '일반 파일도 좋지만 수천 개의 노트에서 백링크를 따라가거나 다른 글의 일부를 불러오려면 한계가 있어요. 저는 마크다운을 디스크에 저장하는 로컬 중심 앱으로 두 장점을 살렸습니다.',
 '대부분의 사람에게 백링크는 과대평가됐어요. 한 달 동안 몇 번이나 따라갔는지 세어 보니 고작 열한 번이었거든요. 검색은 수백 번 했어요. 멋진 그래프보다 검색을 개선하는 편이 낫습니다.',
 '제 경험도 그래요. 그래프 화면은 예쁘지만 필요한 자료를 찾을 때 활용한 적은 한 번도 없어요.',
 '손글씨 얘기도 해볼까요? 저는 회의 중에는 종이에 쓰고 사진으로 찍어 같은 폴더에 보관합니다. 기억에 더 잘 남고 서식을 만지느라 회의를 놓치는 일도 줄었어요.',
 '설정에 빠지는 게 문제죠. 이것저것 조절할 수 있으면 정작 할 일을 미루게 됩니다. 제약 자체가 장점일 수 있어요.',
 '저는 같은 방식을 3년째 씁니다. 날짜별 파일에 주제별 제목을 달고 연도별 폴더만 둬요. 태그 없이 나머지는 검색으로 해결합니다. 단순하지만 고장 난 적이 없어요.',
 '단순하고 꾸준한 게 목표라는 데 동의해요. 선택한 이유도 적어 두세요. 여덟 달 뒤 바꾸고 싶어질 때 과거의 내가 미리 답을 해 주니까요.',
 '내보낼 때 이미지나 첨부 파일도 확인하세요. 글은 보통 남아도 첨부 파일은 자주 사라집니다.',
 '동의합니다. 별도 프로그램 없이 열 수 있는 압축 파일로 내보내고 다시 불러올 수 있어야 제 노트를 맡깁니다.']

def localize(page,task,scenario=None):
    if scenario=='S16':
        page=page.replace('수용 인원·층·장비는 목록에 보입니다. <b>예약 가능 시간은','층과 장비는 목록에 보입니다. <b>수용 인원과 예약 가능 시간은')
        page=page.replace('<span class="cap">', '<span class="cap" style="visibility:hidden">')
    page=re.sub(r'<title>.*?</title>', '<title>'+dict(search='자료실에서 정보 찾기',booking='회의실 예약',flight='항공권 예약',shopping='온라인 쇼핑',forum='게시판 댓글 작성',form='비품 반납 양식 작성',compare='노트북 비교')[task]+'</title>',page)
    page=page.replace('lang="en"','lang="ko"')
    page=re.sub(r'Find the room number for the Tuesday evening ceramics class.*?shortcut\.', '화요일 저녁 도예 수업의 강의실 번호를 찾아 아래에 입력하세요.',page,flags=re.S)
    page=re.sub(r'Fill in one row per item.*?fixing\.', '한 행에 한 품목씩 입력하세요. 자산 번호는 여섯 자리, 수량은 정수입니다. 제출 시 수정할 칸이 표시됩니다.',page,flags=re.S)
    for src,ko in LABELS.items():
        page=page.replace('placeholder="'+src+'"','placeholder="'+ko+'"')
        page=page.replace('<option>'+src+'</option>', '<option value="'+src+'">'+ko+'</option>')
        page=re.sub(r'(?<=>)(\s*)'+re.escape(src)+r'(\s*)(?=<)',lambda m:m[1]+ko+m[2],page)
    if task=='search':
        page=page.replace('var view =', 'for(const [key,[title,body]] of Object.entries('+json.dumps(ARTICLES)+')) Object.assign(ARTICLES[key],{title,body});\n  var view =').replace('"Search results"','"검색 결과"')
    if task=='forum':
        page=page.replace('var t = document', 'POSTS.forEach((p,i)=>{p[2]='+json.dumps(POSTS)+'[i];p[1]=p[1].replace(/ days? ago/,"일 전").replace(" hours ago","시간 전")});\n  var t = document')
    for a,b in [('Add to cart','장바구니 담기'),('in stock','재고 있음'),('backordered','입고 예정'),('free shipping','무료배송'),(' on " + $("depart")',' 출발일 " + $("depart")')]:
        page=page.replace(a,b)
    return page.replace(" + x.c + ", ' + ({bags:"가방",audio:"오디오",desk:"책상용품",outdoor:"야외용품"})[x.c] + ')
