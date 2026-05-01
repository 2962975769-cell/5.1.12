import re
from collections import Counter
from typing import Dict, List, Optional, Tuple
from enum import Enum

from src.utils import EmotionType


class EmotionAnalyzer:
    def __init__(self, language: str = "zh"):
        self.language = language
        self._init_emotion_lexicons()
        
        try:
            import nltk
            nltk.download('vader_lexicon', quiet=True)
            from nltk.sentiment import SentimentIntensityAnalyzer
            self.vader_analyzer = SentimentIntensityAnalyzer()
            self.has_vader = True
        except Exception:
            self.vader_analyzer = None
            self.has_vader = False
        
        self.transformer_model = None
        self.has_transformers = False
        
        try:
            from transformers import pipeline
            self.transformer_pipeline = pipeline
            self.has_transformers = True
        except ImportError:
            self.transformer_pipeline = None
            self.has_transformers = False
    
    def _init_emotion_lexicons(self):
        self.zh_positive_words = {
            '开心', '高兴', '快乐', '幸福', '喜悦', '愉快', '兴奋', '激动', '满足',
            '感恩', '感谢', '喜欢', '热爱', '欣赏', '赞叹', '美好', '精彩', '美妙',
            '温馨', '温暖', '浪漫', '甜蜜', '美好', '完美', '优秀', '出色', '杰出',
            '很棒', '太棒', '真好', '开心', '快乐', '愉快', '欢乐', '喜悦', '惊喜',
            '感动', '温暖', '幸福', '满足', '欣慰', '安心', '平静', '放松', '舒适',
            '希望', '期待', '憧憬', '梦想', '愿望', '期待', '盼望', '渴望', '向往'
        }
        
        self.zh_negative_words = {
            '难过', '伤心', '痛苦', '悲伤', '哭泣', '难受', '沮丧', '失落', '绝望',
            '愤怒', '生气', '恼火', '气愤', '不满', '失望', '遗憾', '后悔', '愧疚',
            '害怕', '恐惧', '担忧', '焦虑', '紧张', '压力', '不安', '烦躁', '厌烦',
            '讨厌', '厌恶', '恶心', '反感', '无聊', '空虚', '寂寞', '孤独', '孤单',
            '伤心', '难过', '痛苦', '悲伤', '哭泣', '流泪', '心碎', '绝望', '无助',
            '糟糕', '差劲', '恶劣', '可怕', '恐怖', '糟糕', '糟糕透了', '惨', '惨了'
        }
        
        self.zh_neutral_words = {
            '工作', '学习', '生活', '日常', '普通', '平常', '一般', '正常', '通常',
            '今天', '明天', '昨天', '星期', '月份', '年份', '日期', '时间', '时刻',
            '事情', '事件', '活动', '会议', '聚会', '见面', '约会', '约定', '安排'
        }
        
        self.en_positive_words = {
            'happy', 'joy', 'love', 'excited', 'wonderful', 'great', 'amazing', 'fantastic',
            'excellent', 'perfect', 'beautiful', 'awesome', 'brilliant', 'superb', 'terrific',
            'delighted', 'thrilled', 'ecstatic', 'blissful', 'content', 'satisfied', 'grateful',
            'hopeful', 'optimistic', 'proud', 'confident', 'peaceful', 'calm', 'relaxed',
            'inspired', 'motivated', 'energetic', 'passionate', 'enthusiastic', 'cheerful'
        }
        
        self.en_negative_words = {
            'sad', 'unhappy', 'depressed', 'miserable', 'gloomy', 'heartbroken', 'devastated',
            'angry', 'frustrated', 'annoyed', 'irritated', 'furious', 'outraged', 'resentful',
            'afraid', 'scared', 'fearful', 'terrified', 'anxious', 'worried', 'stressed',
            'disappointed', 'regretful', 'guilty', 'ashamed', 'embarrassed', 'humiliated',
            'bored', 'tired', 'exhausted', 'weary', 'empty', 'lonely', 'isolated', 'hopeless'
        }
        
        self.mood_keywords = {
            EmotionType.HAPPY: [
                '开心', '高兴', '快乐', '幸福', '喜悦', '兴奋', '激动', '满足',
                'happy', 'joy', 'delighted', 'excited', 'glad', 'pleased', 'thrilled'
            ],
            EmotionType.SAD: [
                '难过', '伤心', '痛苦', '悲伤', '沮丧', '失落', '绝望', '哭泣',
                'sad', 'unhappy', 'depressed', 'miserable', 'gloomy', 'heartbroken'
            ],
            EmotionType.ANGRY: [
                '愤怒', '生气', '恼火', '气愤', '不满', '烦躁', '厌烦',
                'angry', 'furious', 'irritated', 'annoyed', 'frustrated', 'outraged'
            ],
            EmotionType.FEARFUL: [
                '害怕', '恐惧', '担忧', '焦虑', '紧张', '不安',
                'afraid', 'scared', 'fearful', 'anxious', 'worried', 'terrified'
            ],
            EmotionType.SURPRISED: [
                '惊讶', '惊喜', '震惊', '意外', '突然',
                'surprised', 'shocked', 'amazed', 'astonished', 'stunned'
            ],
            EmotionType.DISGUSTED: [
                '厌恶', '恶心', '反感', '讨厌',
                'disgusted', 'repulsed', 'revolted', 'nauseated'
            ],
            EmotionType.NEUTRAL: [
                '平静', '普通', '平常', '一般', '正常',
                'neutral', 'calm', 'peaceful', 'relaxed', 'composed'
            ],
            EmotionType.EXCITED: [
                '兴奋', '激动', '期待', '盼望',
                'excited', 'thrilled', 'eager', 'anticipating'
            ],
            EmotionType.CALM: [
                '平静', '安静', '宁静', '放松',
                'calm', 'peaceful', 'serene', 'tranquil', 'relaxed'
            ],
            EmotionType.NOSTALGIC: [
                '怀旧', '回忆', '往事', '当年', '以前',
                'nostalgic', 'memories', 'remembering', 'reminiscing'
            ]
        }
    
    def analyze_emotion(self, text: str) -> Dict[EmotionType, float]:
        if not text or not text.strip():
            return {EmotionType.NEUTRAL: 1.0}
        
        text = text.lower()
        scores: Dict[EmotionType, float] = {}
        
        for emotion, keywords in self.mood_keywords.items():
            score = self._calculate_keyword_score(text, keywords)
            if score > 0:
                scores[emotion] = score
        
        if self.has_vader and self.language == "en":
            vader_scores = self._analyze_with_vader(text)
            for emotion, score in vader_scores.items():
                if emotion in scores:
                    scores[emotion] = (scores[emotion] + score) / 2
                else:
                    scores[emotion] = score
        
        if self.has_transformers:
            transformer_scores = self._analyze_with_transformers(text)
            for emotion, score in transformer_scores.items():
                if emotion in scores:
                    scores[emotion] = (scores[emotion] + score) / 2
                else:
                    scores[emotion] = score
        
        if not scores:
            lexicon_scores = self._analyze_with_lexicon(text)
            scores = lexicon_scores
        
        if not scores:
            scores = {EmotionType.NEUTRAL: 1.0}
        
        scores = self._normalize_scores(scores)
        
        return scores
    
    def _calculate_keyword_score(self, text: str, keywords: List[str]) -> float:
        count = 0
        text_lower = text.lower()
        
        for keyword in keywords:
            if keyword.lower() in text_lower:
                count += 1
                positions = [m.start() for m in re.finditer(re.escape(keyword.lower()), text_lower)]
                count += len(positions) - 1
        
        word_count = len(text.split())
        if word_count == 0:
            return 0.0
        
        return min(count / max(word_count, 1) * 3, 1.0)
    
    def _analyze_with_vader(self, text: str) -> Dict[EmotionType, float]:
        if not self.vader_analyzer:
            return {}
        
        try:
            scores = self.vader_analyzer.polarity_scores(text)
            result: Dict[EmotionType, float] = {}
            
            compound = scores.get('compound', 0)
            
            if compound > 0.3:
                result[EmotionType.HAPPY] = min(compound * 1.5, 1.0)
            elif compound < -0.3:
                result[EmotionType.SAD] = min(abs(compound) * 1.5, 1.0)
            else:
                result[EmotionType.NEUTRAL] = 0.5
            
            pos_score = scores.get('pos', 0)
            neg_score = scores.get('neg', 0)
            neu_score = scores.get('neu', 0)
            
            if pos_score > 0.2:
                result[EmotionType.HAPPY] = max(result.get(EmotionType.HAPPY, 0), pos_score)
            if neg_score > 0.2:
                result[EmotionType.SAD] = max(result.get(EmotionType.SAD, 0), neg_score)
            
            return result
        except Exception:
            return {}
    
    def _analyze_with_transformers(self, text: str) -> Dict[EmotionType, float]:
        if not self.has_transformers:
            return {}
        
        try:
            if self.transformer_model is None:
                classifier = self.transformer_pipeline(
                    "text-classification",
                    model="bhadresh-savani/bert-base-uncased-emotion",
                    return_all_scores=True
                )
                self.transformer_model = classifier
            
            predictions = self.transformer_model(text[:512])
            
            emotion_map = {
                'sadness': EmotionType.SAD,
                'joy': EmotionType.HAPPY,
                'love': EmotionType.HAPPY,
                'anger': EmotionType.ANGRY,
                'fear': EmotionType.FEARFUL,
                'surprise': EmotionType.SURPRISED,
            }
            
            result: Dict[EmotionType, float] = {}
            for pred in predictions[0]:
                label = pred.get('label', '')
                score = pred.get('score', 0)
                
                emotion = emotion_map.get(label)
                if emotion:
                    if emotion in result:
                        result[emotion] = max(result[emotion], score)
                    else:
                        result[emotion] = score
            
            return result
        except Exception:
            return {}
    
    def _analyze_with_lexicon(self, text: str) -> Dict[EmotionType, float]:
        result: Dict[EmotionType, float] = {}
        
        if self.language == "zh":
            positive_count = sum(1 for word in self.zh_positive_words if word in text)
            negative_count = sum(1 for word in self.zh_negative_words if word in text)
        else:
            positive_count = sum(1 for word in self.en_positive_words if word in text.lower())
            negative_count = sum(1 for word in self.en_negative_words if word in text.lower())
        
        total = positive_count + negative_count
        if total > 0:
            if positive_count > negative_count:
                result[EmotionType.HAPPY] = positive_count / total
            elif negative_count > positive_count:
                result[EmotionType.SAD] = negative_count / total
        
        return result
    
    def _normalize_scores(self, scores: Dict[EmotionType, float]) -> Dict[EmotionType, float]:
        if not scores:
            return {EmotionType.NEUTRAL: 1.0}
        
        total = sum(scores.values())
        if total == 0:
            return {EmotionType.NEUTRAL: 1.0}
        
        normalized = {emotion: score / total for emotion, score in scores.items()}
        
        return normalized
    
    def get_dominant_emotion(self, scores: Dict[EmotionType, float]) -> Tuple[EmotionType, float]:
        if not scores:
            return EmotionType.NEUTRAL, 1.0
        
        dominant = max(scores.items(), key=lambda x: x[1])
        return dominant[0], dominant[1]
    
    def analyze_multiple_texts(self, texts: List[str]) -> Dict[EmotionType, float]:
        all_scores: List[Dict[EmotionType, float]] = []
        
        for text in texts:
            if text and text.strip():
                score = self.analyze_emotion(text)
                all_scores.append(score)
        
        if not all_scores:
            return {EmotionType.NEUTRAL: 1.0}
        
        aggregated: Dict[EmotionType, float] = {}
        for scores in all_scores:
            for emotion, value in scores.items():
                if emotion in aggregated:
                    aggregated[emotion] += value
                else:
                    aggregated[emotion] = value
        
        count = len(all_scores)
        aggregated = {emotion: value / count for emotion, value in aggregated.items()}
        
        return self._normalize_scores(aggregated)
