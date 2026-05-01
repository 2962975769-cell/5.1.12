import re
from collections import Counter
from typing import List, Dict, Optional, Set, Tuple
import math


class KeywordExtractor:
    def __init__(self, language: str = "zh", top_n: int = 10):
        self.language = language
        self.top_n = top_n
        self._init_stop_words()
        
        try:
            import jieba
            self.jieba = jieba
            self.has_jieba = True
        except ImportError:
            self.jieba = None
            self.has_jieba = False
        
        try:
            import nltk
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            nltk.download('averaged_perceptron_tagger', quiet=True)
            from nltk.tokenize import word_tokenize
            from nltk.corpus import stopwords
            self.nltk_tokenize = word_tokenize
            self.nltk_stopwords = set(stopwords.words('english'))
            self.has_nltk = True
        except Exception:
            self.nltk_tokenize = None
            self.nltk_stopwords = set()
            self.has_nltk = False
        
        self.rake_keywords = None
    
    def _init_stop_words(self):
        self.zh_stop_words = {
            '的', '了', '是', '在', '有', '和', '与', '或', '这', '那', '我', '你', '他',
            '她', '它', '们', '就', '都', '也', '很', '还', '又', '再', '已', '被', '把',
            '让', '给', '向', '从', '到', '于', '中', '上', '下', '里', '外', '前', '后',
            '左', '右', '东', '西', '南', '北', '个', '只', '些', '每', '各', '某', '另',
            '什么', '怎么', '为什么', '哪', '谁', '多少', '几', '啊', '吧', '呢', '吗',
            '哦', '嗯', '唉', '啦', '呀', '嘛', '哈', '嘿', '喂', '嗯', '唔', '哼',
            '能', '会', '可', '要', '想', '愿', '敢', '肯', '该', '应', '须', '必',
            '着', '过', '地', '得', '之', '其', '以', '而', '与', '及', '或', '若',
            '如', '似', '像', '比', '较', '更', '最', '太', '挺', '真', '好', '非常',
            '今天', '明天', '昨天', '今年', '去年', '明年', '现在', '时候', '时间',
            '今天', '明天', '后天', '前天', '昨天', '星期', '周', '月', '年', '日',
            '上午', '下午', '晚上', '早晨', '傍晚', '中午', '凌晨', '午夜', '夜间'
        }
        
        self.en_stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
            'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare', 'ought',
            'used', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her',
            'us', 'them', 'my', 'your', 'his', 'its', 'our', 'their', 'mine', 'yours',
            'this', 'that', 'these', 'those', 'what', 'which', 'who', 'whom', 'whose',
            'when', 'where', 'why', 'how', 'all', 'each', 'every', 'both', 'few',
            'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only',
            'own', 'same', 'so', 'than', 'too', 'very', 'just', 'also', 'now', 'here',
            'there', 'then', 'once', 'if', 'because', 'as', 'until', 'while', 'of',
            'up', 'down', 'out', 'off', 'over', 'under', 'again', 'further', 'about'
        }
        
        self.context_keywords = {
            'weather': ['天气', '晴', '雨', '雪', '云', '风', '冷', '热', '温', '晒',
                       'weather', 'sunny', 'rainy', 'snowy', 'cloudy', 'windy', 'cold', 'hot'],
            'location': ['地点', '位置', '地方', '城市', '国家', '街道', '路', '区',
                        'location', 'place', 'city', 'country', 'street', 'road', 'area'],
            'activity': ['活动', '工作', '学习', '会议', '聚会', '约会', '旅行', '游玩',
                        'activity', 'work', 'study', 'meeting', 'party', 'date', 'trip', 'travel'],
            'people': ['朋友', '家人', '同事', '同学', '老师', '学生', '父母', '孩子',
                      'friend', 'family', 'colleague', 'classmate', 'teacher', 'student', 'parent'],
            'mood': ['心情', '情绪', '感觉', '感受', '开心', '难过', '高兴', '悲伤',
                    'mood', 'feeling', 'emotion', 'happy', 'sad', 'joy', 'depressed']
        }
    
    def extract_keywords(self, text: str) -> List[str]:
        if not text or not text.strip():
            return []
        
        if self.language == "zh":
            tokens = self._tokenize_chinese(text)
        else:
            tokens = self._tokenize_english(text)
        
        tokens = self._filter_tokens(tokens)
        
        if not tokens:
            return []
        
        tfidf_keywords = self._extract_tfidf(tokens)
        rake_keywords = self._extract_rake(tokens, text)
        
        combined = self._combine_keywords(tfidf_keywords, rake_keywords)
        
        return combined[:self.top_n]
    
    def _tokenize_chinese(self, text: str) -> List[str]:
        if self.has_jieba:
            tokens = list(self.jieba.cut(text))
        else:
            tokens = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z0-9]+', text)
        
        return [token.strip() for token in tokens if token.strip()]
    
    def _tokenize_english(self, text: str) -> List[str]:
        if self.has_nltk:
            tokens = self.nltk_tokenize(text)
        else:
            tokens = re.findall(r'\b\w+\b', text.lower())
        
        return [token.strip().lower() for token in tokens if token.strip()]
    
    def _filter_tokens(self, tokens: List[str]) -> List[str]:
        filtered = []
        
        for token in tokens:
            if len(token) < 2:
                continue
            
            if re.match(r'^\d+$', token):
                continue
            
            if self.language == "zh":
                if token in self.zh_stop_words:
                    continue
            else:
                if token.lower() in self.en_stop_words:
                    continue
                if token.lower() in self.nltk_stopwords:
                    continue
            
            filtered.append(token)
        
        return filtered
    
    def _extract_tfidf(self, tokens: List[str]) -> Dict[str, float]:
        tf = Counter(tokens)
        total = len(tokens)
        
        tf_scores = {word: count / total for word, count in tf.items()}
        
        doc_count = 1
        idf_scores = {word: math.log(doc_count + 1) for word in tf_scores}
        
        tfidf_scores = {word: tf_scores[word] * idf_scores[word] for word in tf_scores}
        
        return tfidf_scores
    
    def _extract_rake(self, tokens: List[str], original_text: str) -> Dict[str, float]:
        phrases = self._extract_phrases(original_text)
        
        word_scores: Dict[str, float] = {}
        word_degree: Dict[str, int] = {}
        word_freq: Dict[str, int] = {}
        
        for phrase in phrases:
            phrase_tokens = self._tokenize_chinese(phrase) if self.language == "zh" else self._tokenize_english(phrase)
            phrase_tokens = self._filter_tokens(phrase_tokens)
            
            if not phrase_tokens:
                continue
            
            phrase_len = len(phrase_tokens)
            
            for token in phrase_tokens:
                word_freq[token] = word_freq.get(token, 0) + 1
                word_degree[token] = word_degree.get(token, 0) + phrase_len
        
        for word in word_freq:
            if word_freq[word] > 0:
                word_scores[word] = word_degree[word] / word_freq[word]
        
        phrase_scores = {}
        for phrase in phrases:
            phrase_tokens = self._tokenize_chinese(phrase) if self.language == "zh" else self._tokenize_english(phrase)
            phrase_tokens = self._filter_tokens(phrase_tokens)
            
            if not phrase_tokens:
                continue
            
            score = sum(word_scores.get(token, 0) for token in phrase_tokens)
            if phrase not in phrase_scores or score > phrase_scores[phrase]:
                phrase_scores[phrase] = score
        
        for word, score in word_scores.items():
            if word not in phrase_scores:
                phrase_scores[word] = score
        
        return phrase_scores
    
    def _extract_phrases(self, text: str) -> List[str]:
        if self.language == "zh":
            delimiters = r'[，。；：？！、\s]+|[,.?!;:]+'
            phrases = re.split(delimiters, text)
        else:
            delimiters = r'[,.?!;:]+|\s+'
            phrases = re.split(delimiters, text)
        
        return [phrase.strip() for phrase in phrases if phrase.strip() and len(phrase.strip()) > 1]
    
    def _combine_keywords(self, tfidf_scores: Dict[str, float], rake_scores: Dict[str, float]) -> List[str]:
        combined_scores: Dict[str, float] = {}
        
        for word, score in tfidf_scores.items():
            combined_scores[word] = score
        
        for word, score in rake_scores.items():
            if word in combined_scores:
                combined_scores[word] = (combined_scores[word] + score * 0.5) / 2
            else:
                combined_scores[word] = score * 0.5
        
        context_bonus = self._get_context_bonus(combined_scores.keys())
        for word, bonus in context_bonus.items():
            if word in combined_scores:
                combined_scores[word] += bonus
        
        sorted_keywords = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
        
        return [keyword for keyword, score in sorted_keywords]
    
    def _get_context_bonus(self, words: List[str]) -> Dict[str, float]:
        bonuses: Dict[str, float] = {}
        
        for word in words:
            for category, keywords in self.context_keywords.items():
                if word in keywords:
                    bonuses[word] = bonuses.get(word, 0) + 0.1
        
        return bonuses
    
    def extract_from_multiple_texts(self, texts: List[str]) -> List[str]:
        all_keywords: List[Dict[str, float]] = []
        
        for text in texts:
            if text and text.strip():
                tokens = self._tokenize_chinese(text) if self.language == "zh" else self._tokenize_english(text)
                tokens = self._filter_tokens(tokens)
                
                if tokens:
                    tfidf = self._extract_tfidf(tokens)
                    all_keywords.append(tfidf)
        
        if not all_keywords:
            return []
        
        aggregated: Dict[str, float] = {}
        for keyword_dict in all_keywords:
            for word, score in keyword_dict.items():
                if word in aggregated:
                    aggregated[word] += score
                else:
                    aggregated[word] = score
        
        context_bonus = self._get_context_bonus(aggregated.keys())
        for word, bonus in context_bonus.items():
            if word in aggregated:
                aggregated[word] += bonus
        
        sorted_keywords = sorted(aggregated.items(), key=lambda x: x[1], reverse=True)
        
        return [keyword for keyword, score in sorted_keywords[:self.top_n]]
    
    def extract_environment_features(self, text: str) -> Dict[str, List[str]]:
        features: Dict[str, List[str]] = {
            'weather': [],
            'location': [],
            'activity': [],
            'people': [],
            'time': []
        }
        
        if not text or not text.strip():
            return features
        
        tokens = self._tokenize_chinese(text) if self.language == "zh" else self._tokenize_english(text)
        
        for category, keywords in self.context_keywords.items():
            if category in features:
                matched = [token for token in tokens if token in keywords]
                if matched:
                    features[category] = list(set(matched))
        
        time_patterns = [
            r'\d{4}年\d{1,2}月\d{1,2}日',
            r'\d{4}-\d{1,2}-\d{1,2}',
            r'\d{1,2}月\d{1,2}日',
            r'[上下]午\d{1,2}点',
            r'\d{1,2}:\d{2}',
            r'今天|明天|昨天|前天|后天',
            r'上午|下午|晚上|早晨|傍晚|凌晨|中午',
            r'今年|去年|明年',
            r'这[周月年]|上[周月年]|下[周月年]'
        ]
        
        for pattern in time_patterns:
            matches = re.findall(pattern, text)
            if matches:
                features['time'].extend(matches)
        
        for category in features:
            features[category] = list(set(features[category]))
        
        return features
