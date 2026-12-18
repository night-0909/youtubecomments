# youtubecomments
Extract comments and chat messages of a Youtube channel (videos, shorts, streams and posts)

chat.py : extract chat messages of all ended streams and Premiere videos of a Youtube channel.<br />
chat-one.py : same as chat.py but for one specific video<br />
comment_APIV3.py : extract comments of videos (type : streams/videos/shorts) of a Youtube channel.<br />
comment_list_APIV3.py : extract comments of a list of videos ids.<br />
comment-one_APIV3.py : extract comments of one video.<br />
community.py : extract Posts tab (posts + comments) of a Youtube channel.<br />

Modules used and some edits to do :<br />
- I use scrapetube (https://github.com/dermasmid/scrapetube) and made some edits.<br />
See my version : https://github.com/night-0909/scrapetube<br />
- I use youtube-comment-downloader (https://github.com/egbertbouman/youtube-comment-downloader/) and made one little edit.<br />
See my version : https://github.com/night-0909/youtube-comment-downloader<br />
- I use chat_downloader version (https://github.com/xenova/chat-downloader) and made some edits.<br />
See my versions : https://github.com/night-0909/chat-downloader<br />
- I use youtube-community-tab (https://github.com/HoloArchivists/youtube-community-tab) and made some edits.<br />
See my version : https://github.com/night-0909/youtube-community-tab<br />
- I use autoindent (https://github.com/ANoneTypeOn/autoindent) and made some small edits.<br />
See my version : https://github.com/night-0909/autoindent<br />

chat.py, chat-one.py and community.py accept cookies from Youtube account.<br />
You'll have better results if you use cookies : bypass bot detection, rate limits, access to members-only content, login required content.<br />
Procedure to export cookies from Youtube : read https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies and https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp
