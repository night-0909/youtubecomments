# -*- encoding: utf-8 -*-

import scrapetube
from datetime import datetime
import dateutil.parser
from bs4 import BeautifulSoup
import sys
import requests, json
from urllib3.util.retry import Retry
from autoindent import Indent
from zoneinfo import ZoneInfo

class Program():
    def __init__(self, idchannel, urlchannel, youtubeKey, session_params, tz, output_dirs, dateFormats):
        self.idchannel = idchannel
        self.urlchannel = urlchannel
        self.youtubeKey = youtubeKey
        self.session_params = session_params
        self.tzinfo = ZoneInfo(tz)
        self.output_dirs = output_dirs
        self.dateFormats = dateFormats
        self.loggingfile = None
        self.resultfile = None
        self.sessionGoogleApis = None
        self.indentReply = 4
        
        self.start()
        
    def start(self):
        self.initLoggingFile()
        print("Starting program")
        self.writelog("Starting program")
        self.initSessionGoogleApis()
        self.initChannel()
        self.initResultFile()
            
    def initLoggingFile(self):
        loggingfilename = self.output_dirs['log_file'] + "comment_" + self.idchannel + ".log"
        try:
            self.loggingfile = open(loggingfilename, "a", encoding="utf-8")
        except Exception as e:
            print(e)
            self.exitProgram()
    
    def initResultFile(self):
        dateNow = self.getDateNow()
        resultfilename = self.output_dirs['result_file'] + "comment_" + self.idchannel + "_" + dateNow['dateFileString'] +  ".txt"
        try:
            self.resultfile = open(resultfilename, "w", encoding="utf-8")
        except Exception as e:
            print(e)
            self.exitProgram()
    
    def getDateNow(self):
        timestamp_now = datetime.now().timestamp()
        date = datetime.fromtimestamp(timestamp_now, self.tzinfo)
        dateString = date.strftime(self.dateFormats['dateString'])
        dateDBString = date.strftime(self.dateFormats['dateDBString'])
        dateFileString = date.strftime(self.dateFormats['dateFileString'])
        
        dateNow = {"dateString": dateString, "dateDBString": dateDBString, "dateFileString": dateFileString}
        
        return dateNow

    def writelog(self, message):
        dateNow = self.getDateNow()
        self.loggingfile.write(dateNow["dateString"] + " : " + message + "\n")
        # Write in real time
        self.loggingfile.flush()
            
    def writeresult(self, message):
        self.resultfile.write(message)
        # Write in real time
        #self.resultfile.flush()

    def initSessionGoogleApis(self):
        # Youtube Data API V3 can sometimes return HTTP status 400 and 403 whereas request is valid, and sending this same request succeeds.        
        self.sessionGoogleApis = self.create_session(status_forcelist=(400, 403, 408, 425, 429, 500, 502, 503, 504))

    def create_session(
        self,
        retries=3,
        backoff_factor=1,
        backoff_jitter=0.5,
        allowed_methods=frozenset(["GET", "POST", "HEAD", "OPTIONS"]),
        status_forcelist=(408, 425, 429, 500, 502, 503, 504),
    ):

        session = requests.Session()
        
        retry = Retry(
            total=retries,
            backoff_factor=backoff_factor,
            backoff_jitter=backoff_jitter,
            allowed_methods=allowed_methods,
            status_forcelist=status_forcelist,
            raise_on_status=False
        )

        adapter = requests.adapters.HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def split_list(self, lst, chunk_size):
        chunks = []
        for i in range(0, len(lst), chunk_size):
            chunks.append(lst[i:i + chunk_size])
        return chunks

    def initChannel(self):
        # Get handle from idchannel
        channelInfosURL = "https://www.googleapis.com/youtube/v3/channels?key=" + self.youtubeKey + "&id=" + self.idchannel + "&part=snippet"
        print(channelInfosURL)
        try:
            response = self.sessionGoogleApis.get(channelInfosURL, timeout=(3.05, 20))
            channelInfosResponse = response.text
            if response.status_code == 200:
                channel_json = json.loads(channelInfosResponse)       
                
                if channel_json.get('pageInfo').get('totalResults') == 0:
                    print(f"[×] channel={self.idchannel} Error channelInfosURL {channelInfosURL} : channel not found")
                    self.writelog(f"[×] channel={self.idchannel} Error channelInfosURL {channelInfosURL} : channel not found")
                    self.exitProgram()                
                
                item = channel_json.get('items')[0]
                snippet = item.get('snippet')
                handle = snippet.get('customUrl')[1:len(snippet.get('customUrl'))]
                self.urlchannel = "https://www.youtube.com/@" + handle
            else:
                print(f"[×] channel={self.idchannel} Response of channelInfosURL {channelInfosURL} isn't OK : {response.status_code} {response.text}")
                self.writelog(f"[×] channel={self.idchannel} Response of channelInfosURL {channelInfosURL} isn't OK : {response.status_code} {response.text}")
                self.exitProgram()
        except Exception as e:
            print(f"[×] channel={self.idchannel} Error channelInfosURL {channelInfosURL} : {e}")
            self.writelog(f"[×] channel={self.idchannel} Error channelInfosURL {channelInfosURL} : {e}")
            self.exitProgram()

    # Used when errors/exceptions occured and when we want to exit right now
    def exitProgram(self):
        try:
            self.writelog("Execution had errors")
            self.writelog("Ending program")
        except Exception as e:
            print(e)

        self.clean()
        sys.exit(1)
    
    # Used at the end of program without errors/exceptions and when errors/exception occured
    def clean(self):
        try:
            # Close Files
            if self.loggingfile is not None:
                self.loggingfile.close()
            if self.resultfile is not None:    
                self.resultfile.close()
        except Exception as e:
            print("Error cleaning up : " + str(e))
    
    def main(self):
        self.writelog("Channel " + self.urlchannel + " id : " + self.idchannel)        
        self.writeresult("Channel " + self.urlchannel + " id : " + self.idchannel)
        self.writeresult("\n\n")
        
        # Get all comments on videos
        videotypes = ["streams", "videos", "shorts"]
        for videotype in videotypes:
            num_videos_processed = 0
            try:
                videos = scrapetube.get_channel(channel_id=self.idchannel, content_type=videotype, cookies=self.session_params["cookies"], sort_by="newest")
                videosList = list(videos)
                print(videosList)
            except Exception as e:
                print(f"[×] Error scrapetube getting {videotype} : {e}")
                self.writelog(f"[×] Error scrapetube getting {videotype} : {e}")
                self.exitProgram()
                        
            num_videosList = len(videosList)
            print(f"Type : {videotype} (total : {num_videosList})")
            self.writelog(f"Type : {videotype} (total : {num_videosList})")
            self.writeresult(f"Type : {videotype} (total : {num_videosList})")
            self.writeresult("\n\n")

            # Get additional infos of videos, 50 at once to optimize quota

            # Create a new dict videosWithInfosList that will store videoId as key, and scrapetube and youtube data api values as value
            videosWithInfosList = {}
            for v in videosList:
                videosWithInfosList[v['videoId']] = v
                
            chunk_size = 50
            videosWithInfosList_chunk = self.split_list(videosList, chunk_size)

            for videos_chunk in videosWithInfosList_chunk:
                videoIdListChunk = []                
                for video in videos_chunk:
                    videoIdListChunk.append(video['videoId'])

                videoIdListChunkStr = ','.join(videoIdListChunk)

                # Get additional infos of videos
                additionnalInfosURL = "https://www.googleapis.com/youtube/v3/videos?key=" + self.youtubeKey + "&id=" + videoIdListChunkStr + "&part=snippet,contentDetails,liveStreamingDetails,statistics"
                print(additionnalInfosURL)
                try:
                    response = self.sessionGoogleApis.get(additionnalInfosURL, timeout=(3.05, 20))
                    additionnalInfosResponse = response.text
                    if response.status_code == 200:
                        video_json = json.loads(additionnalInfosResponse)
                        if video_json.get('pageInfo').get('totalResults') == 0:                        
                            print(f"[×] {additionnalInfosURL} : no result")
                            self.writelog(f"[×] {additionnalInfosURL} : no result")
                            continue
                    else:
                        print(f"[×] Response of additionnalInfosURL {additionnalInfosURL} isn't OK : {response.status_code} {response.text}")
                        self.writelog(f"[×] Response of additionnalInfosURL {additionnalInfosURL} isn't OK : {response.status_code} {response.text}")
                        self.exitProgram()
                except Exception as e:
                    print(f"[×] Error additionnalInfosURL {additionnalInfosURL} : {e}")
                    self.writelog(f"[×] Error additionnalInfosURL {additionnalInfosURL} : {e}")
                    self.exitProgram()

                # Store video informations from Youtube Data API
                videos_additionnalInfos = video_json.get('items')
                for video_add in videos_additionnalInfos:
                    videosWithInfosList[video_add.get('id')]['youtube_api'] = video_add

            # Browse every video
            for video_key, video_info in videosWithInfosList.items():
                idVideo = video_info['videoId']
                url = f"https://www.youtube.com/watch?v={idVideo}"
                print(url)

                if "youtube_api" not in video_info:
                    print(f"[×] idVideo={idVideo} video not found")
                    self.writelog(f"[×] idVideo={idVideo} video not found")
                    continue
                
                self.writeresult(f"videoURL : {url}")
                
                lastParentReplies = 0
                idComment = 0
                
                snippet = video_info["youtube_api"].get('snippet')
                dateVideo = snippet.get('publishedAt')
                dateVideo_object = dateutil.parser.isoparse(dateVideo)
                dateVideo_text = dateVideo_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                
                title = snippet.get('title')
                description = snippet.get('description')

                contentDetails = video_info["youtube_api"].get('contentDetails')
                duration = contentDetails.get('duration', '')
                durationString = duration[2:len(duration)]

                self.writeresult("\n")
                print("Title : " + title)
                self.writeresult("Title : " + title)
                self.writeresult("\n")
                print("Date : " + dateVideo_text)
                self.writeresult("Date : " + dateVideo_text)
               
                # Get liveStreamingDetails infos
                if "liveStreamingDetails" in video_info["youtube_api"]:
                    if snippet.get("liveBroadcastContent") == "none":                    
                        actualStartTime_object = dateutil.parser.isoparse(video_info["youtube_api"].get("liveStreamingDetails").get("actualStartTime", ""))
                        actualStartTime_text = actualStartTime_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                        actualEndTime_object = dateutil.parser.isoparse(video_info["youtube_api"].get("liveStreamingDetails").get("actualEndTime", ""))
                        actualEndTime_text = actualEndTime_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])

                        print("start : " + actualStartTime_text)
                        self.writeresult(" (start : " + actualStartTime_text)
                        print("end : " + actualEndTime_text)
                        self.writeresult(" end : " + actualEndTime_text + ")")
                    elif snippet.get("liveBroadcastContent") == "live":
                        actualStartTime_object = dateutil.parser.isoparse(video_info["youtube_api"].get("liveStreamingDetails").get("actualStartTime", ""))
                        actualStartTime_text = actualStartTime_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                        actualEndTime_text = "live"
                        durationString = "None"

                        print("start : " + actualStartTime_text)
                        self.writeresult(" (start : " + actualStartTime_text)
                        print("end : " + actualEndTime_text)
                        self.writeresult(" end : " + actualEndTime_text + ")")
                    elif snippet.get("liveBroadcastContent") == "upcoming":
                        actualscheduledStartTime_object = dateutil.parser.isoparse(video_info["youtube_api"].get("liveStreamingDetails").get("scheduledStartTime", ""))
                        actualscheduledStartTime_text = actualscheduledStartTime_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                        durationString = "None"

                        print("scheduled : " + actualscheduledStartTime_text)
                        self.writeresult(" (scheduled : " + actualscheduledStartTime_text + ")")                    
                    
                #self.writeresult("\n")
                #print(str(description))
                #self.writeresult(str(description))                
                self.writeresult("\n")
                print("Duration : " + durationString)
                self.writeresult("Duration : " + durationString)
                self.writeresult("\n")
                
                print("Comments :")
                self.writeresult("Comments :")
                 
                # Get comments
                hasMoreComments = True
                nextPageTokenComments = 0
                nextPageTokenCommentsString = ""
                    
                while hasMoreComments is True:
                    if nextPageTokenComments != 0 :
                        nextPageTokenCommentsString = "&pageToken=" + nextPageTokenComments
                        
                    commentsURL = "https://www.googleapis.com/youtube/v3/commentThreads?key=" + self.youtubeKey + "&videoId=" + idVideo + \
                                  "&part=id,replies,snippet&maxResults=100" + nextPageTokenCommentsString
                    print(commentsURL)
                    try:
                        response = self.sessionGoogleApis.get(commentsURL, timeout=(3.05, 20))
                        commentsResponse = response.text
                        if response.status_code == 200:
                            comments_json = json.loads(commentsResponse)                           
                        elif response.status_code == 404:
                            # Video 
                            comments_json = json.loads(commentsResponse)                           
                            print(f"[×] idVideo={idVideo} Response of commentsURL {commentsURL} isn't OK : {response.status_code} {response.text}, error={comments_json['error']['message']}")
                            self.writelog(f"[×] idVideo={idVideo} Response of commentsURL {commentsURL} isn't OK : {response.status_code} {response.text}, error={comments_json['error']['message']}")
                            break
                        elif response.status_code == 403:
                            # Cases where comments are turned off or insufficient permissions, see https://developers.google.com/youtube/v3/docs/errors#commentThreads_youtube.commentThreads.list
                            comments_json = json.loads(commentsResponse)
                            self.writeresult("\n")
                            self.writeresult(f"{comments_json['error']['message']}")
                            break
                        else:
                            print(f"[×] idVideo={idVideo} Response of commentsURL {commentsURL} isn't OK : {response.status_code} {response.text}")
                            self.writelog(f"[×] idVideo={idVideo} Response of commentsURL {commentsURL} isn't OK : {response.status_code} {response.text}")
                            self.exitProgram()
                    except Exception as e:
                        print(f"[×] idVideo={idVideo} Error commentsURL {commentsURL} : {e}")
                        self.writelog(f"[×] idVideo={idVideo} Error commentsURL {commentsURL} : {e}")
                        self.exitProgram()
                
                    items = comments_json.get('items')
                    if len(items) > 0:
                        self.writeresult("\n")
                    
                    for item in items:
                        idComment = item.get('id')
                        snippet = item.get('snippet')
                        realsnippet = snippet.get('topLevelComment').get('snippet')
                        author = realsnippet.get('authorDisplayName')
                        channelId = realsnippet.get('authorChannelId').get('value')
                        text = realsnippet.get('textDisplay')
                        datePublish = realsnippet.get('publishedAt')
                        dateUpdate = realsnippet.get('updatedAt')

                        # Transform 2025-02-04T18:03:53Z to self.dateFormats["dateString"]
                        datePublish_object = dateutil.parser.isoparse(datePublish)
                        datePublish_text = datePublish_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                        publish_dateString = datePublish_text

                        update_dateString = ""
                        if dateUpdate != datePublish:
                            #dateUpdate_object = datetime.fromisoformat(dateUpdate)
                            dateUpdate_object = dateutil.parser.isoparse(dateUpdate)
                            dateUpdate_text = dateUpdate_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                            update_dateString = " (last edited on " + dateUpdate_text + ")"
                        
                        # Clean HTML :
                        # replace unicode characters by utf-8
                        # first replace <br> by new lines
                        # then delete all HTML tags
                        # https://www.geeksforgeeks.org/python/how-to-remove-html-tags-from-string-in-python/
                        text = text.replace("\r\n", "<br>")
                        text = text.replace("\r", "<br>")
                        text = text.replace("<br>", "\n")
                        soup = BeautifulSoup(text, "html.parser")
                        textComment = soup.get_text()

                        print(publish_dateString + update_dateString + " " + author + " (" + channelId + ")" + " : " + textComment)
                        self.writeresult(publish_dateString + update_dateString + " " + author + " (" + channelId + ")" + " : " + textComment)
                        self.writeresult("\n")

                        # Get replies of comment
                        
                        if snippet.get('totalReplyCount') > 0:
                            hasMoreReplies = True
                            nextPageTokenReplies = 0
                            nextPageTokenRepliesString = ""
                            
                            print("*** Replies : " + str(snippet.get('totalReplyCount')) + " ***")
                            self.writeresult("*** Replies : " + str(snippet.get('totalReplyCount')) + " ***\n")

                            # item.get('replies').get('comments') can be missing in some cases :
                            # all comments are filtered by Youtube, or from a blocked author or when Youtube Data API bugs (because if you call same request again comments are present)
                            # So, to be sure we call /comments endpoint
                            
                            # Length of item.get('replies').get('comments') can be different from snippet.get('totalReplyCount') in some cases :
                            # some comments are filtered by Youtube, or from a blocked author or when Youtube Data API only returned a part of replies (see documentation)
                            # So, in these cases we call /comments endpoint 
                            
                            if len(item.get('replies', {}).get('comments', {})) == 0:
                                print(f"No replies found for idVideo={idVideo}, idComment={idComment}, totalReplyCount={snippet.get('totalReplyCount')} : replies={item.get('replies')}")
                                self.writelog(f"No replies found for idVideo={idVideo}, idComment={idComment}, totalReplyCount={snippet.get('totalReplyCount')} : replies={item.get('replies')}")

                            # All replies are in replies object
                            if len(item.get('replies', {}).get('comments', {})) == snippet.get('totalReplyCount'):
                                replies = item.get('replies').get('comments')
                                for reply in replies :
                                    realsnippet = reply.get('snippet')
                                    author = realsnippet.get('authorDisplayName')
                                    channelId = realsnippet.get('authorChannelId').get('value')
                                    text = realsnippet.get('textDisplay')
                                    datePublish = realsnippet.get('publishedAt')
                                    dateUpdate = realsnippet.get('updatedAt')

                                    # Transform 2025-02-04T18:03:53Z to self.dateFormats["dateString"]
                                    #datePublish_object = datetime.fromisoformat(datePublish)
                                    datePublish_object = dateutil.parser.isoparse(datePublish)
                                    datePublish_text = datePublish_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                                    publish_dateString = datePublish_text

                                    update_dateString = ""
                                    if dateUpdate != datePublish:
                                        #dateUpdate_object = datetime.fromisoformat(dateUpdate)
                                        dateUpdate_object = dateutil.parser.isoparse(dateUpdate)
                                        dateUpdate_text = dateUpdate_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                                        update_dateString = " (last edited on " + dateUpdate_text + ")"
                                    
                                    # Clean HTML :
                                    # first replace <br> by new lines
                                    # then delete all HTML tags
                                    # https://www.geeksforgeeks.org/python/how-to-remove-html-tags-from-string-in-python/
                                    text = text.replace("\r\n", "<br>")
                                    text = text.replace("\r", "<br>")
                                    text = text.replace("<br>", "\n")
                                    soup = BeautifulSoup(text, "html.parser")
                                    textComment = soup.get_text()

                                    lineComment = publish_dateString + update_dateString + " " + author + " (" + channelId + ")" + " : " + textComment
                                    print(lineComment)
                                    # Indent each reply to be sure to visually identify replies to comment.
                                    # Because replies number can't be different from displayed replies (eg blocked user).
                                    indent_line = Indent()
                                    indent_line.add(lineComment, self.indentReply)
                                    self.writeresult(str(indent_line))
                                    self.writeresult("\n")
                                    lastParentReplies = idComment
                                    
                                self.writeresult("\n")
                                hasMoreReplies = False
                            else:
                                # Get replies from /comments endpoint
                                while hasMoreReplies is True:
                                    if nextPageTokenReplies != 0 :
                                        nextPageTokenRepliesString = "&pageToken=" + nextPageTokenReplies
                                        
                                    repliesURL = "https://www.googleapis.com/youtube/v3/comments?key=" + self.youtubeKey + "&parentId=" + idComment + \
                                    "&part=id,snippet&maxResults=100" + nextPageTokenRepliesString
                                    print(repliesURL)

                                    try:
                                        response = self.sessionGoogleApis.get(repliesURL, timeout=(3.05, 20))
                                        repliesResponse = response.text
                                        if response.status_code == 200:
                                            replies_json = json.loads(repliesResponse)
                                        elif response.status_code == 404:
                                            # Comment parentId not found
                                            replies_json = json.loads(repliesResponse)
                                            print(f"[×] idVideo={idVideo} Response of repliesURL {repliesURL} isn't OK : {response.status_code} {response.text}, error={replies_json['error']['message']}")
                                            self.writelog(f"[×] idVideo={idVideo} Response of repliesURL {repliesURL} isn't OK : {response.status_code} {response.text}, error={replies_json['error']['message']}")
                                            break
                                        elif response.status_code == 403:
                                            # Cases where comments are turned off or insufficient permissions, see https://developers.google.com/youtube/v3/docs/errors#comments_youtube.comments.list
                                            replies_json = json.loads(repliesResponse)
                                            self.writeresult("\n")
                                            self.writeresult(f"{replies_json['error']['message']}")
                                            break
                                        else:
                                            print(f"[×] idVideo={idVideo} Response of repliesURL {repliesURL} isn't OK : {response.status_code} {response.text}")
                                            self.writelog(f"[×] idVideo={idVideo} Response of repliesURL {repliesURL} isn't OK : {response.status_code} {response.text}")
                                            self.exitProgram()
                                    except Exception as e:
                                        print(f"[×] idVideo={idVideo} Error repliesURL {repliesURL} : {e}")
                                        self.writelog(f"[×] idVideo={idVideo} Error repliesURL {repliesURL} : {e}")
                                        self.exitProgram()

                                    replies = replies_json.get('items')
                                    for reply in replies:
                                        realsnippet = reply.get('snippet')
                                        author = realsnippet.get('authorDisplayName')
                                        channelId = realsnippet.get('authorChannelId').get('value')
                                        text = realsnippet.get('textDisplay')
                                        datePublish = realsnippet.get('publishedAt')
                                        dateUpdate = realsnippet.get('updatedAt')

                                        # Transform 2025-02-04T18:03:53Z to self.dateFormats["dateString"]
                                        #datePublish_object = datetime.fromisoformat(datePublish)
                                        datePublish_object = dateutil.parser.isoparse(datePublish)
                                        datePublish_text = datePublish_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                                        publish_dateString = datePublish_text

                                        update_dateString = ""
                                        if dateUpdate != datePublish:
                                            #dateUpdate_object = datetime.fromisoformat(dateUpdate)
                                            dateUpdate_object = dateutil.parser.isoparse(dateUpdate)
                                            dateUpdate_text = dateUpdate_object.astimezone(self.tzinfo).strftime(self.dateFormats["dateString"])
                                            update_dateString = " (last edited on " + dateUpdate_text + ")"
                                        
                                        # Clean HTML :
                                        # first replace <br> by new lines
                                        # then delete all HTML tags
                                        # https://www.geeksforgeeks.org/python/how-to-remove-html-tags-from-string-in-python/
                                        text = text.replace("\r\n", "<br>")
                                        text = text.replace("\r", "<br>")
                                        text = text.replace("<br>", "\n")
                                        soup = BeautifulSoup(text, "html.parser")
                                        textComment = soup.get_text()

                                        lineComment = publish_dateString + update_dateString + " " + author + " (" + channelId + ")" + " : " + textComment
                                        print(lineComment)
                                        # Indent each reply to be sure to visually identify replies to comment.
                                        # Because replies number can't be different from displayed replies (eg blocked user).
                                        indent_line = Indent()
                                        indent_line.add(lineComment, self.indentReply)
                                        self.writeresult(str(indent_line))
                                        self.writeresult("\n")
                                        lastParentReplies = idComment

                                    # Get continue token
                                    if "nextPageToken" in replies_json:
                                        nextPageTokenReplies = replies_json["nextPageToken"]
                                    else:
                                        hasMoreReplies = False
                                    
                                self.writeresult("\n")                           

                    # Get continue token
                    if "nextPageToken" in comments_json:
                        nextPageTokenComments = comments_json["nextPageToken"]
                    else:
                        hasMoreComments = False
                    
                # We add new line only if last comment is not a reply of a comment or no comments
                if lastParentReplies != idComment:
                    self.writeresult("\n")

                # No comment, we add two newlines
                if lastParentReplies == 0 and idComment == 0:
                    self.writeresult("\n\n")
                    
                num_videos_processed = num_videos_processed + 1
            
            print(f"Processed : {num_videos_processed}")
            self.writelog(f"Processed : {num_videos_processed}")            
            
        print("Execution was OK")
        self.writelog("Execution was OK")
        print("Ending program")
        self.writelog("Ending program")
        self.clean()

if __name__ == "__main__":
    # Paths
    output_dirs = {'log_file': "",
                'result_file': ""
    }    
    # Youtube
    urlchannel = "https://www.youtube.com/@your_channel"
    idchannel = '' # Found channel id on Youtube by clicking "Share channel" then "Copy channel ID"
    youtubeKey = '' # YouTube API Key from Google Cloud, see https://helano.github.io/help.html
    session_params = {"cookies": ""}    
    # Format
    tz = "Europe/Paris"
    dateFormats = {"dateString": "%d/%m/%Y %H:%M:%S", "dateDBString": "%Y-%m-%d %H:%M:%S", "dateFileString": "%d%m%Y%H%M%S"}

    # Launch
    program = Program(idchannel, urlchannel, youtubeKey, tz, output_dirs, dateFormats)
    program.main()
    
