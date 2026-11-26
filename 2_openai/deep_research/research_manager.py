import asyncio
import json
from typing import AsyncGenerator

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# ✅ Your existing agents + schemas
from planner_agent import planner_agent, WebSearchPlan, WebSearchItem
from search_agent import search_agent
from writer_agent import writer_agent, ReportData
from email_agent import email_agent


class ResearchManager:

    def __init__(self):
        self.app_name = "research_app"
        self.user_id = "user"
        self.session_id = "session"

        self.session_service = InMemorySessionService()
        self._session_initialized = False

        # ✅ One runner per agent (required for your ADK version)
        self.planner_runner = Runner(
            agent=planner_agent,
            app_name=self.app_name,
            session_service=self.session_service,
        )

        self.search_runner = Runner(
            agent=search_agent,
            app_name=self.app_name,
            session_service=self.session_service,
        )

        self.writer_runner = Runner(
            agent=writer_agent,
            app_name=self.app_name,
            session_service=self.session_service,
        )

        self.email_runner = Runner(
            agent=email_agent,
            app_name=self.app_name,
            session_service=self.session_service,
        )

    # ----------------------------
    # CORE HELPERS
    # ----------------------------

    async def _run_agent(self, runner: Runner, text_input: str):
        content = types.Content(
            role="user",
            parts=[types.Part(text=text_input)],
        )
        
        # ✅ run ADK in background thread
        events_list = await asyncio.to_thread(
            lambda: list(
                runner.run(
                    user_id=self.user_id,
                    session_id=self.session_id,
                    new_message=content,
                )
            )
        )

        for event in events_list:
            if event.is_final_response():
                return event

        return None

    def _extract_structured(self, event, model_cls):
        if event is None:
            raise RuntimeError("Agent returned no response")

        raw_text = event.content.parts[0].text

        try:
            data = json.loads(raw_text)
        except Exception:
            raise ValueError(f"Invalid JSON from model:\n{raw_text}")

        return model_cls.model_validate(data)

    def _extract_text(self, event):
        if event is None:
            return None
        return event.content.parts[0].text

    # ----------------------------
    # PIPELINE STEPS
    # ----------------------------

    async def plan_searches(self, query: str) -> WebSearchPlan:
        print("Planning searches...")

        event = await self._run_agent(
            self.planner_runner,
            f"Query: {query}",
        )

        plan = self._extract_structured(event, WebSearchPlan)

        print(f"Will perform {len(plan.searches)} searches")
        return plan

    async def search(self, item: WebSearchItem) -> str | None:
        input_text = f"""
        Search term: {item.query}
        Reason for searching: {item.reason}
        """

        try:
            event = await self._run_agent(self.search_runner, input_text)
            return self._extract_text(event)
        except Exception:
            return None

    async def perform_searches(self, search_plan: WebSearchPlan) -> list[str]:
        print("Searching...")

        tasks = [
            asyncio.create_task(self.search(item))
            for item in search_plan.searches
        ]

        results = []
        completed = 0

        for task in asyncio.as_completed(tasks):
            result = await task
            if result:
                results.append(result)

            completed += 1
            print(f"Searching... {completed}/{len(tasks)} completed")

        print("Finished searching")
        return results

    async def write_report(self, query: str, search_results: list[str]) -> ReportData:
        print("Thinking about report...")

        input_text = f"""
        Original query: {query}

        Summarized search results:
        {search_results}
        """

        event = await self._run_agent(self.writer_runner, input_text)

        report = self._extract_structured(event, ReportData)

        print("Finished writing report")
        return report

    async def send_email(self, report: ReportData) -> None:
        print("Writing email...")

        await self._run_agent(
            self.email_runner,
            report.markdown_report,
        )

        print("Email sent")

    # ----------------------------
    # MAIN PIPELINE
    # ----------------------------

    async def run(self, query: str) -> AsyncGenerator[str, None]:

        # ✅ Ensure session exists (only once)
        if not self._session_initialized:
            await self.session_service.create_session(
                app_name=self.app_name,
                user_id=self.user_id,
                session_id=self.session_id,
            )
            self._session_initialized = True

        print("Starting research...")
        yield "Starting research..."

        search_plan = await self.plan_searches(query)
        yield "Searches planned, starting..."

        search_results = await self.perform_searches(search_plan)
        yield "Searches complete, writing report..."

        report = await self.write_report(query, search_results)
        yield "Report written, sending email..."

        await self.send_email(report)
        yield "Email sent, research complete"

        yield report.markdown_report

