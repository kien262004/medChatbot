from langchain.prompts import PromptTemplate

from ..core import get_llm
from medical_rag import MedicalRAG
from ..prompt_templates import MEDICAL_REPHRASE_PROMPT, MEDICAL_ANSWER_PROMPT

class MedicalPipeline:
    def __init__(self, cfg):
        self.llm = get_llm()
        self.similarity_threshold = 0.7 
        self.medical_rag = MedicalRAG(cfg)
        self._init_prompt()
        self.rephrase_chain = self.rephrase_prompt | self.llm
        self.answer_chain = self.answer_prompt | self.llm
    
    def _init_prompt(self):
        self.rephrase_prompt = PromptTemplate(input_variables=["question"], template=MEDICAL_REPHRASE_PROMPT)
        self.answer_prompt = PromptTemplate(input_variables=["context", "question"], template=MEDICAL_ANSWER_PROMPT)

    def process_medical_answer(self, query: str, context: list = []) -> str:
        results = self.answer_chain.invoke({"question": query, "context": context})
        return results

    def process_medical_rephrase(self, query: str) -> str:
        results = self.rephrase_chain.invoke({"question": query})
        return results

    def query(self, user_query, max_attempts: int = 3):
        query = user_query
        for attempt in range(max_attempts):
            # 1. Query RAG to extract relevant documents
            results = self.medical_rag.query(query)
            thresholded_results = [res.payload["text"] for res in results if res.payload["score"] >= self.similarity_threshold]
            
            # 2. If threshold is met → run RAG
            if thresholded_results:
                result = self.process_medical_answer(query, context=thresholded_results)                
                return result

            # 3. If not met → rephrase question
            rephrased = self.process_medical_rephrase(query)
            print(f"DEBUG: Rephrased: {rephrased}")
            query = rephrased

        # 4. If still not met after 3 attempts
        return "Xin lỗi, tôi không thể tìm thấy thông tin phù hợp về thuốc bạn hỏi."