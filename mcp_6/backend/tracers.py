# from agents import TracingProcessor, Trace, Span
# from .database import write_log
# import secrets
# import string

# ALPHANUM = string.ascii_lowercase + string.digits 

# def make_trace_id(tag: str) -> str:
#     """
#     Return a string of the form 'trace_<tag><random>',
#     where the total length after 'trace_' is 32 chars.
#     """
#     tag += "0"
#     pad_len = 32 - len(tag)
#     random_suffix = ''.join(secrets.choice(ALPHANUM) for _ in range(pad_len))
#     return f"trace_{tag}{random_suffix}"

# class LogTracer(TracingProcessor):

#     def get_name(self, trace_or_span: Trace | Span) -> str | None:
#         trace_id = trace_or_span.trace_id
#         name = trace_id.split("_")[1]
#         if '0' in name:
#             return name.split("0")[0]
#         else:
#             return None

#     def on_trace_start(self, trace) -> None:
#         name = self.get_name(trace)
#         if name:
#             write_log(name, "trace", f"Started: {trace.name}")

#     def on_trace_end(self, trace) -> None:
#         name = self.get_name(trace)
#         if name:
#             write_log(name, "trace", f"Ended: {trace.name}")

#     def on_span_start(self, span) -> None:
#         name = self.get_name(span)
#         type = span.span_data.type if span.span_data else "span"
#         if name:
#             message = "Started"
#             if span.span_data:
#                 if span.span_data.type:
#                     message += f" {span.span_data.type}"
#                 if hasattr(span.span_data, "name") and span.span_data.name:
#                     message += f" {span.span_data.name}"
#                 if hasattr(span.span_data, "server") and span.span_data.server:
#                     message += f" {span.span_data.server}"
#             if span.error:
#                 message += f" {span.error}"
#             write_log(name, type, message)

#     def on_span_end(self, span) -> None:
#         name = self.get_name(span)
#         type = span.span_data.type if span.span_data else "span"
#         if name:
#             message = "Ended"
#             if span.span_data:
#                 if span.span_data.type:
                    
#                     message += f" {span.span_data.type}"
#                 if hasattr(span.span_data, "name") and span.span_data.name:
#                     message += f" {span.span_data.name}"
#                 if hasattr(span.span_data, "server") and span.span_data.server:
#                     message += f" {span.span_data.server}"
#             if span.error:
#                 message += f" {span.error}"
#             write_log(name, type, message)

#     def force_flush(self) -> None:
#         pass

#     def shutdown(self) -> None:
#         pass

from google.adk.plugins.base_plugin import BasePlugin

from .database import write_log


class LogTracer(BasePlugin):
    """Write ADK lifecycle events to the trader application log."""

    def __init__(self, trader_name: str):
        super().__init__(name=f"log_tracer_{trader_name.lower()}")
        self.trader_name = trader_name

    async def before_agent_callback(
        self,
        *,
        agent,
        callback_context,
    ):
        write_log(
            self.trader_name,
            "agent",
            f"Started agent {agent.name}",
        )

        return None

    async def after_agent_callback(
        self,
        *,
        agent,
        callback_context,
    ):
        write_log(
            self.trader_name,
            "agent",
            f"Ended agent {agent.name}",
        )

        return None

    async def before_model_callback(
        self,
        *,
        callback_context,
        llm_request,
    ):
        write_log(
            self.trader_name,
            "generation",
            "Started model generation",
        )

        return None

    async def after_model_callback(
        self,
        *,
        callback_context,
        llm_response,
    ):
        write_log(
            self.trader_name,
            "response",
            "Received model response",
        )

        return None

    async def before_tool_callback(
        self,
        *,
        tool,
        tool_args,
        tool_context,
    ):
        write_log(
            self.trader_name,
            "function",
            f"Started tool {tool.name}",
        )

        return None

    async def after_tool_callback(
        self,
        *,
        tool,
        tool_args,
        tool_context,
        result,
    ):
        write_log(
            self.trader_name,
            "function",
            f"Ended tool {tool.name}",
        )

        return None

    async def on_tool_error_callback(
        self,
        *,
        tool,
        tool_args,
        tool_context,
        error,
    ):
        write_log(
            self.trader_name,
            "function",
            f"Tool {tool.name} failed: {error}",
        )

        return None

    async def on_model_error_callback(
        self,
        *,
        callback_context,
        llm_request,
        error,
    ):
        write_log(
            self.trader_name,
            "response",
            f"Model call failed: {error}",
        )

        return None