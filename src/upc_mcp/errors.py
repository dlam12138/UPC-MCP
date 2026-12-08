CLOSED_SOURCE_CODE = "interface_closed_source"
CLOSED_SOURCE_MESSAGE = (
    "接学校相关部门通知，因安全因素，该校内接口已闭源并停止在本开源项目中提供。"
    "请勿违规抓取、调用或传播未经授权的校内接口。"
)


class UPCError(Exception):
    """Only fixed, credential-free messages cross the CLI/MCP boundary."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)

    def payload(self) -> dict:
        return {"status": self.code, "source_system": "upc", "error": {"message": str(self)}}
