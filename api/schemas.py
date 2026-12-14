from pydantic import BaseModel


class WikiPage(BaseModel):
    """
    Model for a wiki page.
    """

    id: str
    title: str
    content: str
    filePaths: list[str]
    importance: str  # Should ideally be Literal['high', 'medium', 'low']
    relatedPages: list[str]


class WikiSection(BaseModel):
    """
    Model for the wiki sections.
    """

    id: str
    title: str
    pages: list[str]
    subsections: list[str] | None = None


class WikiStructureModel(BaseModel):
    """
    Model for the overall wiki structure.
    """

    id: str
    title: str
    description: str
    pages: list[WikiPage]
    sections: list[WikiSection] | None = None
    rootSections: list[str] | None = None
